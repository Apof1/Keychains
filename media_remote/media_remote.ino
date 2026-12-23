// Spotify tarzı medya kumandası — ESP32 + 2.8" 240x320 SPI TFT (dokunmatik XPT2046)
// PC tarafında pc_bridge/media_bridge.py çalışmalı (USB seri üzerinden konuşurlar).
//
// Gerekli kütüphaneler (Arduino IDE > Library Manager):
//   - Adafruit GFX Library
//   - Adafruit ILI9341   (ekranın ST7789 ise: Adafruit ST7735 and ST7789 Library)
//   - XPT2046_Touchscreen (Paul Stoffregen)

#include <SPI.h>
#include <Adafruit_GFX.h>
#include <XPT2046_Touchscreen.h>
#include <Fonts/FreeSansBold9pt7b.h>
#include <Fonts/FreeSans9pt7b.h>

// ---------------- AYARLAR ----------------
#define USE_ST7789   0     // 2.8" modüllerin çoğu ILI9341'dir. Renkler/ekran bozuksa 1 yap.

// Ekran pinleri (ESP32 VSPI: SCK=18, MOSI=23, MISO=19)
#define TFT_CS    5
#define TFT_DC    2
#define TFT_RST   4
#define TFT_BL   -1        // Arka ışık pini (LED doğrudan 3.3V'a bağlıysa -1)

// Dokunmatik pinleri. Modülde T_CLK/T_DIN/T_DO ekranla aynı SPI'a (18/23/19) bağlanır.
#define TOUCH_CS  21
#define TOUCH_IRQ 255      // T_IRQ bağlı değilse 255

// "Cheap Yellow Display" (ESP32-2432S028R) kullanıyorsan: TOUCH_OWN_SPI 1 yap,
// ekran pinlerini CS=15 DC=2 RST=-1 BL=21, SCK=14 MOSI=13 MISO=12 olarak değiştir,
// TOUCH_CS=33, TOUCH_IRQ=36.
#define TOUCH_OWN_SPI 0
#define TOUCH_SCK  25
#define TOUCH_MOSI 32
#define TOUCH_MISO 39
#define TFT_SCK   18
#define TFT_MOSI  23
#define TFT_MISO  19

// Dokunmatik kalibrasyonu. TOUCH_DEBUG 1 yapıp seri monitörde ham değerlere bak,
// köşelere dokunarak min/max değerlerini bul.
#define TOUCH_DEBUG 0
#define TS_MINX 300
#define TS_MAXX 3800
#define TS_MINY 300
#define TS_MAXY 3800
#define TS_SWAP_XY 0
#define TS_FLIP_X  0
#define TS_FLIP_Y  0

#define BAUD 921600
// -----------------------------------------

#if USE_ST7789
  #include <Adafruit_ST7789.h>
  Adafruit_ST7789 tft(TFT_CS, TFT_DC, TFT_RST);
#else
  #include <Adafruit_ILI9341.h>
  Adafruit_ILI9341 tft(TFT_CS, TFT_DC, TFT_RST);
#endif

#if TOUCH_OWN_SPI
  SPIClass touchSPI(HSPI);
#endif
XPT2046_Touchscreen ts(TOUCH_CS, TOUCH_IRQ);

// Renkler (RGB565)
#define C_BG      0x0841   // #0A0A0A civarı
#define C_PANEL   0x18E3   // #1C1C1C
#define C_GREEN   0x1DCA   // Spotify yeşili #1DB954
#define C_WHITE   0xFFFF
#define C_GRAY    0xB596   // #B3B3B3
#define C_DIM     0x52AA   // #535353

// Yerleşim (yatay 320x240)
#define SCR_W 320
#define SCR_H 240
#define ART_X 10
#define ART_Y 12
#define ART_S 144                 // kapak 144x144 (PC aynı boyutta gönderir)
#define TXT_X (ART_X + ART_S + 12)
#define TXT_W (SCR_W - TXT_X - 8)
#define BAR_X 14
#define BAR_W (SCR_W - 2 * BAR_X)
#define BAR_Y 168                 // ilerleme şeridi canvas'ının üst kenarı
#define BAR_H 22
#define BTN_Y 212
#define BTN_PREV_X 100
#define BTN_PLAY_X 160
#define BTN_NEXT_X 220
#define PLAY_R 22

GFXcanvas16 barCanvas(BAR_W, BAR_H);

// Durum
String title = "", artist = "", album = "";
uint32_t posMs = 0, durMs = 0, posStamp = 0;
bool playing = false, connected = false;
uint32_t lastMsgAt = 0, lastBarDraw = 0, lastTouchAt = 0;
bool touchDown = false;
bool seeking = false;
uint32_t seekPreviewMs = 0;

String lineBuf;
uint16_t rowBuf[ART_S];

// ---------- Yardımcılar ----------
uint32_t currentPos() {
  uint32_t p = posMs;
  if (playing) p += millis() - posStamp;
  if (durMs && p > durMs) p = durMs;
  return p;
}

String fmtTime(uint32_t ms) {
  uint32_t s = ms / 1000;
  char b[12];
  snprintf(b, sizeof(b), "%u:%02u", (unsigned)(s / 60), (unsigned)(s % 60));
  return String(b);
}

int16_t textW(const String &s) {
  int16_t x1, y1; uint16_t w, h;
  tft.getTextBounds(s, 0, 0, &x1, &y1, &w, &h);
  return w;
}

// Metni genişliğe sığacak şekilde en fazla maxLines satıra böl, sonuncuyu "..." ile kes.
int16_t drawWrapped(const String &txt, int16_t x, int16_t y, int16_t w, uint8_t maxLines, int16_t lineH) {
  String rest = txt;
  rest.trim();
  for (uint8_t line = 0; line < maxLines && rest.length(); line++) {
    String cur = rest;
    if (textW(cur) > w) {
      bool last = (line == maxLines - 1);
      if (last) {
        while (cur.length() && textW(cur + "...") > w) cur.remove(cur.length() - 1);
        cur.trim();
        cur += "...";
        rest = "";
      } else {
        // kelime sınırından kır
        int cut = cur.length();
        while (cut > 0 && textW(cur.substring(0, cut)) > w) cut--;
        int sp = cur.lastIndexOf(' ', cut);
        if (sp > 0) cut = sp;
        if (cut <= 0) cut = 1;
        rest = cur.substring(cut);
        rest.trim();
        cur = cur.substring(0, cut);
      }
    } else {
      rest = "";
    }
    tft.setCursor(x, y);
    tft.print(cur);
    y += lineH;
  }
  return y;
}

// ---------- Çizim ----------
void drawArtPlaceholder() {
  tft.fillRoundRect(ART_X, ART_Y, ART_S, ART_S, 6, C_PANEL);
  // basit nota simgesi
  int cx = ART_X + ART_S / 2, cy = ART_Y + ART_S / 2;
  tft.fillCircle(cx - 14, cy + 18, 10, C_DIM);
  tft.fillCircle(cx + 18, cy + 10, 10, C_DIM);
  tft.fillRect(cx - 6, cy - 26, 5, 44, C_DIM);
  tft.fillRect(cx + 26, cy - 34, 5, 44, C_DIM);
  tft.fillRect(cx - 6, cy - 34, 37, 8, C_DIM);
}

void drawInfo() {
  tft.fillRect(TXT_X, ART_Y, SCR_W - TXT_X, ART_S + 2, C_BG);
  tft.setTextWrap(false);

  tft.setFont();
  tft.setTextSize(1);
  tft.setTextColor(connected ? C_GREEN : C_DIM);
  tft.setCursor(TXT_X, ART_Y + 2);
  tft.print(connected ? "SIMDI CALIYOR" : "BAGLANTI BEKLENIYOR");

  int16_t y = ART_Y + 32;
  tft.setFont(&FreeSansBold9pt7b);
  tft.setTextColor(C_WHITE);
  y = drawWrapped(title.length() ? title : String("Muzik calmiyor"), TXT_X, y, TXT_W, 3, 20);

  y += 6;
  tft.setFont(&FreeSans9pt7b);
  tft.setTextColor(C_GRAY);
  y = drawWrapped(artist, TXT_X, y, TXT_W, 2, 19);

  if (album.length() && y < ART_Y + ART_S - 4) {
    tft.setFont();
    tft.setTextColor(C_DIM);
    drawWrapped(album, TXT_X, y + 2, TXT_W, 1, 10);
  }
  tft.setFont();
}

void drawBar() {
  uint32_t p = seeking ? seekPreviewMs : currentPos();
  barCanvas.fillScreen(C_BG);
  const int16_t trackY = 4, pad = 6, trackW = BAR_W - 2 * pad;
  int16_t fill = durMs ? (int32_t)((uint64_t)trackW * p / durMs) : 0;
  barCanvas.fillRoundRect(pad, trackY, trackW, 4, 2, C_DIM);
  if (fill > 0) barCanvas.fillRoundRect(pad, trackY, fill, 4, 2, seeking ? C_GREEN : C_WHITE);
  if (durMs) barCanvas.fillCircle(pad + fill, trackY + 2, seeking ? 6 : 5, C_WHITE);

  barCanvas.setFont();
  barCanvas.setTextSize(1);
  barCanvas.setTextColor(C_GRAY);
  barCanvas.setCursor(pad, 13);
  barCanvas.print(fmtTime(p));
  String d = fmtTime(durMs);
  barCanvas.setCursor(BAR_W - pad - d.length() * 6, 13);
  barCanvas.print(d);

  tft.drawRGBBitmap(BAR_X, BAR_Y, barCanvas.getBuffer(), BAR_W, BAR_H);
}

void drawPlayButton() {
  tft.fillCircle(BTN_PLAY_X, BTN_Y, PLAY_R, C_WHITE);
  if (playing) {
    tft.fillRect(BTN_PLAY_X - 8, BTN_Y - 9, 5, 18, C_BG);
    tft.fillRect(BTN_PLAY_X + 3, BTN_Y - 9, 5, 18, C_BG);
  } else {
    tft.fillTriangle(BTN_PLAY_X - 6, BTN_Y - 10, BTN_PLAY_X - 6, BTN_Y + 10, BTN_PLAY_X + 10, BTN_Y, C_BG);
  }
}

void drawSkip(int16_t cx, bool next, uint16_t col) {
  if (next) {
    tft.fillTriangle(cx - 9, BTN_Y - 9, cx - 9, BTN_Y + 9, cx + 5, BTN_Y, col);
    tft.fillRect(cx + 5, BTN_Y - 9, 3, 19, col);
  } else {
    tft.fillTriangle(cx + 9, BTN_Y - 9, cx + 9, BTN_Y + 9, cx - 5, BTN_Y, col);
    tft.fillRect(cx - 8, BTN_Y - 9, 3, 19, col);
  }
}

void drawControls() {
  tft.fillRect(0, BTN_Y - PLAY_R - 2, SCR_W, 2 * PLAY_R + 4, C_BG);
  drawSkip(BTN_PREV_X, false, C_WHITE);
  drawSkip(BTN_NEXT_X, true, C_WHITE);
  drawPlayButton();
}

void flashButton(int16_t cx, bool next) {
  drawSkip(cx, next, C_GREEN);
  delay(90);
  drawSkip(cx, next, C_WHITE);
}

void drawAll() {
  tft.fillScreen(C_BG);
  drawArtPlaceholder();
  drawInfo();
  drawBar();
  drawControls();
}

// ---------- Seri protokol ----------
// PC -> ESP:
//   S|title|artist|album|pos_ms|dur_ms|playing\n
//   I|w|h\n + w*h*2 bayt RGB565 (little-endian), satır satır
//   A\n  (kapak yok)   N\n (aktif medya yok)
// ESP -> PC:
//   H\n (merhaba, her şeyi yeniden gönder)   C|toggle / C|next / C|prev / C|seek|ms
void sendCmd(const char *c) { Serial.print("C|"); Serial.println(c); }

String field(const String &s, int idx) {
  int start = 0;
  for (int i = 0; i < idx; i++) {
    start = s.indexOf('|', start);
    if (start < 0) return "";
    start++;
  }
  int end = s.indexOf('|', start);
  return end < 0 ? s.substring(start) : s.substring(start, end);
}

void receiveImage(int w, int h) {
  if (w != ART_S || h != ART_S) {  // beklenmeyen boyut: veriyi atla
    size_t skip = (size_t)w * h * 2;
    uint32_t t0 = millis();
    while (skip && millis() - t0 < 3000) if (Serial.available()) { Serial.read(); skip--; }
    return;
  }
  Serial.setTimeout(1000);
  tft.startWrite();
  tft.setAddrWindow(ART_X, ART_Y, w, h);
  for (int y = 0; y < h; y++) {
    size_t got = Serial.readBytes((uint8_t *)rowBuf, w * 2);
    if (got != (size_t)w * 2) break;  // zaman aşımı; PC sonra tekrar gönderir
    tft.writePixels(rowBuf, w, true, false);
  }
  tft.endWrite();
}

void handleLine(const String &l) {
  if (!l.length()) return;
  lastMsgAt = millis();
  if (!connected) { connected = true; drawInfo(); }

  char t = l[0];
  if (t == 'S') {
    String nt = field(l, 1), na = field(l, 2), nal = field(l, 3);
    posMs = field(l, 4).toInt();
    durMs = field(l, 5).toInt();
    posStamp = millis();
    bool np = field(l, 6) == "1";
    if (nt != title || na != artist || nal != album) {
      title = nt; artist = na; album = nal;
      drawInfo();
    }
    if (np != playing) { playing = np; drawPlayButton(); }
    if (!seeking) drawBar();
  } else if (t == 'I') {
    receiveImage(field(l, 1).toInt(), field(l, 2).toInt());
  } else if (t == 'A') {
    drawArtPlaceholder();
  } else if (t == 'N') {
    title = ""; artist = ""; album = ""; posMs = durMs = 0; playing = false;
    drawArtPlaceholder(); drawInfo(); drawBar(); drawPlayButton();
  }
}

void pollSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      String l = lineBuf;
      lineBuf = "";
      handleLine(l);
      return;  // görüntü verisi satırın hemen ardından gelebilir; handleLine okudu
    } else if (c != '\r') {
      if (lineBuf.length() < 600) lineBuf += c;
    }
  }
}

// ---------- Dokunmatik ----------
bool readTouch(int16_t &x, int16_t &y) {
  if (!ts.touched()) return false;
  TS_Point p = ts.getPoint();
  if (p.z < 200) return false;
  int32_t rx = p.x, ry = p.y;
#if TS_SWAP_XY
  int32_t tmp = rx; rx = ry; ry = tmp;
#endif
  x = constrain(map(rx, TS_MINX, TS_MAXX, 0, SCR_W), 0, SCR_W - 1);
  y = constrain(map(ry, TS_MINY, TS_MAXY, 0, SCR_H), 0, SCR_H - 1);
#if TS_FLIP_X
  x = SCR_W - 1 - x;
#endif
#if TS_FLIP_Y
  y = SCR_H - 1 - y;
#endif
#if TOUCH_DEBUG
  Serial.printf("# raw x=%d y=%d z=%d -> %d,%d\n", p.x, p.y, p.z, x, y);
  tft.fillCircle(x, y, 2, C_GREEN);
#endif
  return true;
}

uint32_t barPosFromX(int16_t x) {
  const int16_t pad = 6, trackW = BAR_W - 2 * pad;
  int32_t rel = constrain(x - BAR_X - pad, 0, trackW);
  return (uint64_t)durMs * rel / trackW;
}

void handleTouch() {
  int16_t x, y;
  bool down = readTouch(x, y);
  uint32_t now = millis();

  if (down) {
    lastTouchAt = now;
    // İlerleme çubuğunda sürükleyerek konum seçme
    if (durMs && (seeking || (!touchDown && y >= BAR_Y - 10 && y <= BAR_Y + BAR_H + 2))) {
      seeking = true;
      seekPreviewMs = barPosFromX(x);
      if (now - lastBarDraw > 40) { drawBar(); lastBarDraw = now; }
    } else if (!touchDown && y >= BTN_Y - 30) {
      if (abs(x - BTN_PLAY_X) < 32) {
        sendCmd("toggle");
        playing = !playing;            // anında geri bildirim; PC doğrusunu gönderecek
        posMs = currentPos(); posStamp = now;
        drawPlayButton();
      } else if (abs(x - BTN_NEXT_X) < 34) {
        sendCmd("next");
        flashButton(BTN_NEXT_X, true);
      } else if (abs(x - BTN_PREV_X) < 34) {
        sendCmd("prev");
        flashButton(BTN_PREV_X, false);
      }
    }
    touchDown = true;
  } else if (touchDown && now - lastTouchAt > 80) {  // parmak kalktı
    touchDown = false;
    if (seeking) {
      seeking = false;
      Serial.printf("C|seek|%u\n", (unsigned)seekPreviewMs);
      posMs = seekPreviewMs; posStamp = now;
      drawBar();
    }
  }
}

// ---------- Kurulum ----------
void setup() {
  Serial.setRxBufferSize(8192);
  Serial.begin(BAUD);

  if (TFT_BL >= 0) { pinMode(TFT_BL, OUTPUT); digitalWrite(TFT_BL, HIGH); }

#if TOUCH_OWN_SPI
  SPI.begin(TFT_SCK, TFT_MISO, TFT_MOSI);
  touchSPI.begin(TOUCH_SCK, TOUCH_MISO, TOUCH_MOSI, TOUCH_CS);
  ts.begin(touchSPI);
#else
  ts.begin();
#endif
  ts.setRotation(1);

#if USE_ST7789
  tft.init(240, 320);
#else
  tft.begin(40000000);
#endif
  tft.setRotation(1);  // yatay 320x240

  drawAll();
  Serial.println("H");
}

void loop() {
  pollSerial();
  handleTouch();

  uint32_t now = millis();
  // PC 5 saniyedir sessizse bağlantı koptu say; düzenli olarak merhaba gönder
  if (connected && now - lastMsgAt > 5000) {
    connected = false;
    playing = false;
    drawInfo(); drawPlayButton();
  }
  static uint32_t lastHello = 0;
  if (!connected && now - lastHello > 2000) { Serial.println("H"); lastHello = now; }

  if (!seeking && playing && now - lastBarDraw > 250) {
    drawBar();
    lastBarDraw = now;
  }
}
