<p align="right"><a href="README.md"><img src="docs/dil/tr-on.svg" height="30" alt="Türkçe"></a> <a href="README.en.md"><img src="docs/dil/en-off.svg" height="30" alt="English"></a></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/kapak-dark.svg">
  <img src="docs/kapak-light.svg" alt="Keychains. Anahtarının ucunda yaşayan küçük ekran." width="100%">
</picture>

Anahtarlık boyunda bir kutu, içinde 1,69 inçlik renkli ekran, hareket sensörü ve bir düğme.

<p align="center"><img src="Tasarımlar/ErkoKey/v2_urun_fotosu.png" alt="ErkoKey'in ahşap masada, anahtara takılı çizimi" width="70%"></p>

## Kasalar

| | Tarz |
|---|---|
| **ErkoKey** | Köşeli, taktik görünüm |
| **KızKey** | Kedi kulaklı |
| **GothGirlKey** | Pastel gotik, yarasa kanatlı |

## İçinde ne var

```mermaid
flowchart LR
    P[Pil] --> X[XIAO ESP32-C3]
    X -- SPI --> E[ST7789V2 ekran<br>240 x 280]
    S[MPU6050<br>hareket sensörü] -- I2C --> X
    D[Düğme] --> X
```


| Parça | Bağlantı |
|---|---|
| Seeed XIAO ESP32-C3 | |
| ST7789V2 ekran, 240 × 280 | SCL D8, SDA D10, CS D9, DC D6, BLK D7 |
| MPU6050 hareket sensörü | SDA D4, SCL D5, INT D3 |
| Düğme | D1 ve GND |

<details>
<summary><b>Donanımı denemek</b></summary>
<br>

1. Arduino IDE'de kartı `XIAO_ESP32C3` seç, **USB CDC On Boot** ayarını aç.
2. `Adafruit ST7735 and ST7789` ile `Adafruit GFX` kütüphanelerini kur.
3. [AnahtarlikTest.ino](AnahtarlikTest/AnahtarlikTest.ino) dosyasını **pil takmadan**, USB ile yükle.

</details>

Kasaların STL ve STEP dosyaları [Tasarımlar](Tasarımlar) klasöründe.
