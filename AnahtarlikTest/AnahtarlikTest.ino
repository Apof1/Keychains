/*
  Anahtarlik donanim testi (PIL TAKMADAN, USB ile)
  Kart: Seeed XIAO ESP32-C3

  Kutuphaneler (Library Manager):
    - Adafruit ST7735 and ST7789 Library
    - Adafruit GFX Library
  Arduino IDE ayarlari:
    - Board: "XIAO_ESP32C3"  (esp32 by Espressif Systems paketi)
    - Tools > USB CDC On Boot: "Enabled"   (Serial Monitor icin)

  Baglantilar:
    Ekran:  SCL->D8  SDA->D10  CS->D9  DC->D6  BLK->D7  RES->3V3  VCC->3V3  GND->GND
    MPU:    SDA->D4  SCL->D5   INT->D3  VCC->3V3  GND->GND
    Buton:  D1 <-> GND
*/

#include <SPI.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>

// ---- Pinler (GPIO numaralari, yaninda XIAO etiketi) ----
const int PIN_TFT_SCK  = 8;   // D8
const int PIN_TFT_MOSI = 10;  // D10
const int PIN_TFT_CS   = 9;   // D9
const int PIN_TFT_DC   = 21;  // D6
const int PIN_TFT_BL   = 20;  // D7
const int PIN_BTN      = 3;   // D1
const int PIN_MPU_INT  = 5;   // D3
const int PIN_SDA      = 6;   // D4
const int PIN_SCL      = 7;   // D5

const uint8_t MPU_ADDR = 0x68;

// RST = -1 : RES pini 3V3'e bagli, ekran yazilimla resetlenir
Adafruit_ST7789 tft(&SPI, PIN_TFT_CS, PIN_TFT_DC, -1);

volatile uint32_t intCount = 0;
void IRAM_ATTR onMpuInt() { intCount++; }

// ---------------- MPU6050 yardimcilari ----------------
bool mpuWrite(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(reg);
  Wire.write(val);
  return Wire.endTransmission() == 0;
}

int mpuRead(uint8_t reg, uint8_t *buf, uint8_t len) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return -1;
  int n = Wire.requestFrom((int)MPU_ADDR, (int)len);
  for (int i = 0; i < n; i++) buf[i] = Wire.read();
  return n;
}

bool mpuFound = false;
uint8_t whoAmI = 0;

void mpuInit() {
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(400000);
  mpuFound = mpuWrite(0x6B, 0x00);        // PWR_MGMT_1: uyandir
  delay(50);
  if (!mpuFound) return;
  mpuRead(0x75, &whoAmI, 1);              // WHO_AM_I
  mpuWrite(0x1A, 0x03);                   // CONFIG: DLPF ~44 Hz (ornekleme 1 kHz)
  mpuWrite(0x19, 99);                     // SMPLRT_DIV: 1000/(1+99) = 10 Hz
  mpuWrite(0x1C, 0x00);                   // ACCEL_CONFIG: +-2g
  mpuWrite(0x37, 0x10);                   // INT_PIN_CFG: aktif HIGH, push-pull, 50us darbe, okuyunca temizle
  mpuWrite(0x38, 0x01);                   // INT_ENABLE: DATA_RDY -> INT pini saniyede 10 kez darbe
}

bool mpuAccel(float &ax, float &ay, float &az) {
  uint8_t b[6];
  if (mpuRead(0x3B, b, 6) != 6) return false;
  ax = (int16_t)(b[0] << 8 | b[1]) / 16384.0f;
  ay = (int16_t)(b[2] << 8 | b[3]) / 16384.0f;
  az = (int16_t)(b[4] << 8 | b[5]) / 16384.0f;
  return true;
}

// ---------------- Ekran yardimcilari ----------------
void line(int y, uint16_t color, const char *label, const String &value) {
  tft.fillRect(0, y, 240, 20, ST77XX_BLACK);
  tft.setCursor(10, y);
  tft.setTextColor(ST77XX_WHITE);
  tft.print(label);
  tft.setTextColor(color);
  tft.print(value);
}

// Egim topu kutusu
const int BOX_X = 20, BOX_Y = 150, BOX_W = 200, BOX_H = 110, BALL_R = 8;
int lastBx = -1, lastBy = -1;

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("\n=== Anahtarlik donanim testi ===");

  pinMode(PIN_BTN, INPUT_PULLUP);
  pinMode(PIN_TFT_BL, OUTPUT);
  digitalWrite(PIN_TFT_BL, HIGH);         // arka isik acik

  // MISO = -1 : D9'u MISO olarak almasin (CS icin kullaniyoruz)
  SPI.begin(PIN_TFT_SCK, -1, PIN_TFT_MOSI, -1);
  tft.init(240, 280);                     // 1.69" 240x280. Ekran bos kalirsa: tft.init(240, 280, SPI_MODE3);
  tft.setRotation(0);

  // 1) Renk testi: kirmizi / yesil / mavi / beyaz tam ekran
  const uint16_t cols[] = {ST77XX_RED, ST77XX_GREEN, ST77XX_BLUE, ST77XX_WHITE};
  const char *names[] = {"KIRMIZI", "YESIL", "MAVI", "BEYAZ"};
  for (int i = 0; i < 4; i++) {
    tft.fillScreen(cols[i]);
    Serial.printf("Renk testi: %s\n", names[i]);
    delay(500);
  }

  // 2) Arka isik testi: 3 kez yanip son
  for (int i = 0; i < 3; i++) {
    digitalWrite(PIN_TFT_BL, LOW);  delay(200);
    digitalWrite(PIN_TFT_BL, HIGH); delay(200);
  }

  tft.fillScreen(ST77XX_BLACK);
  tft.setTextSize(2);
  tft.setTextColor(ST77XX_YELLOW);
  tft.setCursor(10, 8);
  tft.print("DONANIM TESTI");

  // 3) MPU
  mpuInit();
  Serial.printf("MPU: %s, WHO_AM_I=0x%02X\n", mpuFound ? "BULUNDU" : "YOK", whoAmI);
  line(36, mpuFound ? ST77XX_GREEN : ST77XX_RED, "MPU: ",
       mpuFound ? String("OK 0x") + String(whoAmI, HEX) : String("YOK!"));

  attachInterrupt(digitalPinToInterrupt(PIN_MPU_INT), onMpuInt, RISING);

  tft.drawRect(BOX_X - 1, BOX_Y - 1, BOX_W + 2, BOX_H + 2, ST77XX_WHITE);
}

uint32_t lastUi = 0, lastIntSnap = 0, lastIntTime = 0, intRate = 0;
uint32_t btnPresses = 0;
bool lastBtn = false;

void loop() {
  // Buton (kenar algilama + basit debounce)
  bool pressed = digitalRead(PIN_BTN) == LOW;
  static uint32_t lastBtnChange = 0;
  if (pressed != lastBtn && millis() - lastBtnChange > 30) {
    lastBtnChange = millis();
    lastBtn = pressed;
    if (pressed) {
      btnPresses++;
      Serial.printf("Buton basildi (%lu)\n", (unsigned long)btnPresses);
    }
  }

  // INT darbe hizi (saniyede ~10 bekleniyor)
  if (millis() - lastIntTime >= 1000) {
    uint32_t c = intCount;
    intRate = c - lastIntSnap;
    lastIntSnap = c;
    lastIntTime = millis();
  }

  if (millis() - lastUi < 100) return;
  lastUi = millis();

  line(60, intRate >= 8 ? ST77XX_GREEN : ST77XX_RED, "INT: ", String(intRate) + "/sn");
  line(84, pressed ? ST77XX_GREEN : ST77XX_WHITE, "BTN: ",
       String(pressed ? "BASILI " : "- ") + "(" + String(btnPresses) + ")");

  float ax = 0, ay = 0, az = 0;
  if (mpuFound && mpuAccel(ax, ay, az)) {
    char buf[40];
    snprintf(buf, sizeof(buf), "%+.2f %+.2f %+.2f", ax, ay, az);
    line(108, ST77XX_CYAN, "", String(buf));

    // Egim topu: anahtarligi egince top kayar
    int cx = BOX_X + BOX_W / 2 + (int)(-ax * (BOX_W / 2 - BALL_R));
    int cy = BOX_Y + BOX_H / 2 + (int)(ay * (BOX_H / 2 - BALL_R));
    cx = constrain(cx, BOX_X + BALL_R, BOX_X + BOX_W - BALL_R - 1);
    cy = constrain(cy, BOX_Y + BALL_R, BOX_Y + BOX_H - BALL_R - 1);
    if (cx != lastBx || cy != lastBy) {
      if (lastBx >= 0) tft.fillCircle(lastBx, lastBy, BALL_R, ST77XX_BLACK);
      tft.fillCircle(cx, cy, BALL_R, pressed ? ST77XX_MAGENTA : ST77XX_GREEN);
      lastBx = cx; lastBy = cy;
    }
  }

  static uint32_t lastLog = 0;
  if (millis() - lastLog > 1000) {
    lastLog = millis();
    Serial.printf("ax=%+.2f ay=%+.2f az=%+.2f  INT=%lu/sn  BTN=%s\n",
                  ax, ay, az, (unsigned long)intRate, pressed ? "BASILI" : "-");
  }
}
