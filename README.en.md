<p align="right"><a href="README.md"><img src="docs/dil/tr-off.svg" height="30" alt="Türkçe"></a> <a href="README.en.md"><img src="docs/dil/en-on.svg" height="30" alt="English"></a></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/kapak-en-dark.svg">
  <img src="docs/kapak-en-light.svg" alt="Keychains. A tiny screen that lives on your keys." width="100%">
</picture>

A box the size of a keychain with a 1.69 inch colour screen, a motion sensor and one button inside.

<p align="center"><img src="Tasarımlar/ErkoKey/v2_urun_fotosu.png" alt="Render of ErkoKey on a wooden table, attached to a key" width="70%"></p>

## Cases

| | Style |
|---|---|
| **ErkoKey** | Angular, tactical look |
| **KızKey** | Cat ears |
| **GothGirlKey** | Pastel goth, bat wings |

## What is inside

```mermaid
flowchart LR
    P[Battery] --> X[XIAO ESP32-C3]
    X -- SPI --> E[ST7789V2 screen<br>240 x 280]
    S[MPU6050<br>motion sensor] -- I2C --> X
    D[Button] --> X
```

| Part | Wiring |
|---|---|
| Seeed XIAO ESP32-C3 | |
| ST7789V2 screen, 240 × 280 | SCL D8, SDA D10, CS D9, DC D6, BLK D7 |
| MPU6050 motion sensor | SDA D4, SCL D5, INT D3 |
| Button | D1 and GND |

<details>
<summary><b>Trying the hardware</b></summary>
<br>

1. In the Arduino IDE pick the board `XIAO_ESP32C3` and turn on **USB CDC On Boot**.
2. Install the `Adafruit ST7735 and ST7789` and `Adafruit GFX` libraries.
3. Upload [AnahtarlikTest.ino](AnahtarlikTest/AnahtarlikTest.ino) over USB, **with no battery connected**.

</details>

STL and STEP files of the cases are in the [Tasarımlar](Tasarımlar) folder.
