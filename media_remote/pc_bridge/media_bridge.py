"""PC <-> ESP32 medya kumandası köprüsü.

Windows'un medya oturumundan (Spotify, tarayıcı vb.) şarkı bilgisi, kapak ve süreyi
okuyup USB seri üzerinden ESP32'ye yollar; ESP32'den gelen dokunmatik komutlarını
(oynat/duraklat, ileri, geri, sar) uygular.

Kullanım:
    python media_bridge.py              # portu otomatik bulur
    python media_bridge.py --port COM5
    python media_bridge.py --dry-run    # ESP32 olmadan, sadece ekrana yazar
"""

import argparse
import asyncio
import datetime as dt
import hashlib
import io
import sys
import time
import unicodedata

import serial
import serial.tools.list_ports
from PIL import Image
from winrt.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as MediaManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
)
from winrt.windows.storage.streams import Buffer, InputStreamOptions

ART_SIZE = 144           # ESP32'deki ART_S ile aynı olmalı
POLL_SEC = 0.5
STATE_EVERY_SEC = 1.0    # değişiklik olmasa da bu sıklıkta durum gönder (ESP için canlılık sinyali)
ESP_USB_IDS = {(0x10C4, 0xEA60), (0x1A86, 0x7523), (0x1A86, 0x55D4), (0x0403, 0x6001), (0x303A, 0x1001)}

# Ekran fontları sadece ASCII; Türkçe ve diğer aksanlı harfleri sadeleştir.
_TRANSLIT = str.maketrans({"ı": "i", "İ": "I", "ş": "s", "Ş": "S", "ğ": "g", "Ğ": "G",
                           "ß": "ss", "æ": "ae", "Æ": "AE", "ø": "o", "Ø": "O", "ł": "l", "Ł": "L",
                           "’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "…": "...", "|": "/"})


def to_ascii(s: str) -> str:
    s = (s or "").translate(_TRANSLIT)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    return " ".join(s.split())


def find_port() -> str | None:
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        if (p.vid, p.pid) in ESP_USB_IDS:
            return p.device
    return ports[0].device if len(ports) == 1 else None


async def pick_session(manager):
    """Spotify açıksa onu, değilse Windows'un 'geçerli' oturumunu seç."""
    sessions = list(manager.get_sessions())
    for s in sessions:
        if "spotify" in (s.source_app_user_model_id or "").lower():
            return s
    return manager.get_current_session()


async def read_thumbnail(props) -> bytes | None:
    if not props.thumbnail:
        return None
    try:
        stream = await props.thumbnail.open_read_async()
        buf = Buffer(stream.size)
        await stream.read_async(buf, buf.capacity, InputStreamOptions.READ_AHEAD)
        return bytes(memoryview(buf)[: buf.length])
    except Exception:
        return None


def to_rgb565(img_bytes: bytes) -> bytes:
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    # Kare olmayan kapakları (ör. YouTube) ortadan kırp
    w, h = img.size
    side = min(w, h)
    img = img.crop(((w - side) // 2, (h - side) // 2, (w + side) // 2, (h + side) // 2))
    img = img.resize((ART_SIZE, ART_SIZE), Image.LANCZOS)
    rgb = img.tobytes()
    out = bytearray(len(rgb) // 3 * 2)
    for i in range(0, len(rgb), 3):
        v = ((rgb[i] & 0xF8) << 8) | ((rgb[i + 1] & 0xFC) << 3) | (rgb[i + 2] >> 3)
        j = i // 3 * 2
        out[j], out[j + 1] = v & 0xFF, v >> 8
    return bytes(out)


def snapshot_state(session, props):
    tl = session.get_timeline_properties()
    info = session.get_playback_info()
    playing = info.playback_status == PlaybackStatus.PLAYING
    pos = tl.position.total_seconds()
    dur = tl.end_time.total_seconds()
    if playing and tl.last_updated_time.year > 1601:
        pos += (dt.datetime.now(dt.timezone.utc) - tl.last_updated_time).total_seconds()
    pos = max(0.0, min(pos, dur)) if dur > 0 else 0.0
    return {
        "title": to_ascii(props.title),
        "artist": to_ascii(props.artist),
        "album": to_ascii(props.album_title),
        "pos_ms": int(pos * 1000),
        "dur_ms": int(dur * 1000),
        "playing": playing,
    }


class Link:
    """Seri port (veya --dry-run'da konsol)."""

    def __init__(self, port: str | None, baud: int, dry: bool):
        self.port, self.baud, self.dry = port, baud, dry
        self.ser: serial.Serial | None = None
        self.rx = b""

    def ensure_open(self) -> bool:
        if self.dry or (self.ser and self.ser.is_open):
            return True
        port = self.port or find_port()
        if not port:
            return False
        try:
            self.ser = serial.Serial(port, self.baud, timeout=0, write_timeout=3)
            print(f"[bağlandı] {port}")
            return True
        except serial.SerialException:
            self.ser = None
            return False

    def close(self):
        if self.ser:
            try:
                self.ser.close()
            except Exception:
                pass
        self.ser = None

    def write(self, data: bytes):
        if self.dry:
            head = data.split(b"\n", 1)[0].decode("ascii", "replace")
            print(">>", head, f"(+{len(data) - len(head) - 1} bayt piksel)" if data.startswith(b"I|") else "")
            return
        self.ser.write(data)

    def read_lines(self) -> list[str]:
        if self.dry:
            return []
        self.rx += self.ser.read(self.ser.in_waiting or 0)
        *lines, self.rx = self.rx.split(b"\n")
        return [l.decode("ascii", "ignore").strip() for l in lines]


async def run(args):
    manager = await MediaManager.request_async()
    link = Link(args.port, args.baud, args.dry_run)

    last_state = None
    last_sent_at = 0.0
    last_art_hash = None
    art_key, art_check_until = None, 0.0

    while True:
        if not link.ensure_open():
            await asyncio.sleep(2)
            continue
        try:
            session = await pick_session(manager)

            # --- ESP32'den gelen komutlar ---
            for line in link.read_lines():
                if line == "H":                       # ESP yeniden başladı: her şeyi tekrar yolla
                    last_state, last_art_hash = None, None
                elif line.startswith("C|") and session:
                    parts = line.split("|")
                    cmd = parts[1]
                    print(f"[komut] {cmd}")
                    if cmd == "toggle":
                        await session.try_toggle_play_pause_async()
                    elif cmd == "next":
                        await session.try_skip_next_async()
                    elif cmd == "prev":
                        await session.try_skip_previous_async()
                    elif cmd == "seek" and len(parts) > 2:
                        ticks = int(parts[2]) * 10_000   # ms -> 100ns
                        await session.try_change_playback_position_async(ticks)
                    last_sent_at = 0                      # sonucu hemen yansıt
                elif line.startswith("#"):
                    print("[esp]", line)

            now = time.monotonic()
            if session is None:
                if last_state != "none" or now - last_sent_at > STATE_EVERY_SEC:
                    link.write(b"N\n")
                    last_state, last_art_hash, last_sent_at = "none", None, now
                await asyncio.sleep(POLL_SEC)
                continue

            props = await session.try_get_media_properties_async()
            state = snapshot_state(session, props)
            track_key = (state["title"], state["artist"])

            changed = last_state is None or last_state == "none" or any(
                state[k] != last_state[k] for k in ("title", "artist", "album", "playing", "dur_ms"))
            # Konum beklenenden 2 sn'den fazla saptıysa (sarma vb.) da gönder
            if not changed and isinstance(last_state, dict) and state["playing"]:
                expected = last_state["pos_ms"] + (now - last_sent_at) * 1000
                changed = abs(state["pos_ms"] - expected) > 2000

            if changed or now - last_sent_at > STATE_EVERY_SEC:
                msg = "S|{title}|{artist}|{album}|{pos_ms}|{dur_ms}|{p}\n".format(p=int(state["playing"]), **state)
                link.write(msg.encode("ascii"))
                if changed and last_state is not None:
                    print(f"[durum] {state['title']} - {state['artist']}  {'▶' if state['playing'] else '⏸'}")
                last_state, last_sent_at = state, now

            # --- Kapak ---
            # Parça değişince Spotify yeni kapağı biraz geç verebilir; birkaç saniye kontrol et.
            if track_key != art_key:
                art_key, art_check_until = track_key, now + 6
            if now < art_check_until or last_art_hash is None:
                raw = await read_thumbnail(props)
                if raw:
                    h = hashlib.md5(raw).hexdigest()
                    if h != last_art_hash:
                        link.write(f"I|{ART_SIZE}|{ART_SIZE}\n".encode() + to_rgb565(raw))
                        last_art_hash = h
                elif last_art_hash != "none":
                    link.write(b"A\n")
                    last_art_hash = "none"

        except (serial.SerialException, OSError) as e:
            print("[bağlantı koptu]", e)
            link.close()
            last_state, last_art_hash = None, None
        except Exception as e:
            print("[hata]", type(e).__name__, e)

        await asyncio.sleep(POLL_SEC)


def main():
    ap = argparse.ArgumentParser(description="ESP32 medya kumandası köprüsü")
    ap.add_argument("--port", help="Seri port (ör. COM5). Verilmezse otomatik bulunur.")
    ap.add_argument("--baud", type=int, default=921600)
    ap.add_argument("--dry-run", action="store_true", help="ESP32 olmadan test et")
    args = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if stream:  # pythonw altında None olur
            stream.reconfigure(errors="replace")
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.exit(main())
