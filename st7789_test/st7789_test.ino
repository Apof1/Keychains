#include <Adafruit_GFX.h>    // Temel grafik kütüphanesi
#include <Adafruit_ST7789.h> // ST7789 donanım kütüphanesi
#include <SPI.h>

// ESP32 pin tanımlamaları
#define TFT_CS    5
#define TFT_RST   4 
#define TFT_DC    2

// ST7789 nesnesini başlat (CS, DC, RST)
Adafruit_ST7789 tft = Adafruit_ST7789(TFT_CS, TFT_DC, TFT_RST);

void setup(void) {
  Serial.begin(115200);
  Serial.println(F("ST7789 Test Basliyor..."));

  // Ekran çözünürlüğüne göre ayarlayın (Örn: 240x240 veya 240x320)
  // Eğer renkler ters görünüyorsa SPI_MODE3 veya SPI_MODE2 deneyebilirsiniz
  tft.init(240, 240, SPI_MODE3); 
  tft.setRotation(0); // Ekran yönü (0 - 3 arası)

  // Ekranı mavi renkle doldur
  tft.fillScreen(ST77XX_BLUE);
  delay(500);

  // Yazı testi
  tft.fillScreen(ST77XX_BLACK);
  tft.setCursor(10, 30);
  tft.setTextColor(ST77XX_WHITE);
  tft.setTextSize(2);
  tft.println("ESP32 + ST7789V3");

  tft.setCursor(10, 70);
  tft.setTextColor(ST77XX_GREEN);
  tft.setTextSize(1);
  tft.println("Test Basarili!");
}

void loop() {
  // Ekranda renk değişimi efekti
  tft.invertDisplay(true);
  delay(1000);
  tft.invertDisplay(false);
  delay(1000);
}
