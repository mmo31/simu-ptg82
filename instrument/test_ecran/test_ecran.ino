/*
  ptg82 Simu shield — test minimal de l'écran OLED (RP2040-Zero)
    écran VCC -> 3V3   GND -> GND   SDA -> GP6   SCK -> GP7   (I2C1 matériel = Wire1)

  LED de la carte : verte = écran trouvé, rouge = aucun écran sur GP6/GP7.
  Écran : mire qui alterne les pilotes SH1106 et SSD1306 toutes les 4 s.
  Le bon pilote est celui où le cadre est complet sur les 4 côtés.
*/
#include <Wire.h>
#include <U8g2lib.h>
#include <hardware/pio.h>
#include <hardware/clocks.h>

U8G2_SH1106_128X64_NONAME_F_2ND_HW_I2C oledSH(U8G2_R0, U8X8_PIN_NONE);
U8G2_SSD1306_128X64_NONAME_F_2ND_HW_I2C oledSSD(U8G2_R0, U8X8_PIN_NONE);
uint8_t adresse = 0;

// LED WS2812 sur GP16, pilotée par PIO (programme « ws2812 » du pico-sdk)
static const uint16_t ws2812_instr[] = {0x6221, 0x1123, 0x1400, 0xa442};
static const pio_program_t ws2812_prog = {ws2812_instr, 4, -1, 0};

void led(uint8_t r, uint8_t g, uint8_t b) {
  static bool pret = false;
  if (!pret) {
    uint off = pio_add_program(pio0, &ws2812_prog);
    pio_gpio_init(pio0, 16);
    pio_sm_set_consecutive_pindirs(pio0, 0, 16, 1, true);
    pio_sm_config c = pio_get_default_sm_config();
    sm_config_set_wrap(&c, off, off + 3);
    sm_config_set_sideset(&c, 1, false, false);
    sm_config_set_sideset_pins(&c, 16);
    sm_config_set_out_shift(&c, false, true, 24);
    sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_TX);
    sm_config_set_clkdiv(&c, clock_get_hz(clk_sys) / 8000000.0f);
    pio_sm_init(pio0, 0, off, &c);
    pio_sm_set_enabled(pio0, 0, true);
    pret = true;
  }
  pio_sm_put_blocking(pio0, 0, (((uint32_t)g << 16) | ((uint32_t)r << 8) | b) << 8);
}

void setup() {
  Serial.begin(115200);
  Wire1.setSDA(6);
  Wire1.setSCL(7);
  Wire1.setClock(20000);   // 20 kHz : très tolérant si une ligne manque de tirage
  Wire1.begin();
  for (uint8_t a = 0x08; a < 0x78 && !adresse; a++) {
    Wire1.beginTransmission(a);
    if (Wire1.endTransmission() == 0) adresse = a;
  }
  if (adresse) {
    led(0, 25, 0);
    oledSH.setI2CAddress(adresse * 2);
    oledSSD.setI2CAddress(adresse * 2);
    oledSH.setBusClock(20000);
    oledSSD.setBusClock(20000);
  } else {
    led(25, 0, 0);
  }
}

void mire(U8G2 &o, const char *pilote) {
  o.clearBuffer();
  o.drawFrame(0, 0, 128, 64);
  o.setFont(u8g2_font_6x10_tf);
  o.drawStr(10, 16, "ptg82 test ecran");
  o.setCursor(10, 32); o.print("pilote "); o.print(pilote);
  o.setCursor(10, 48); o.printf("adresse 0x%02X", adresse);
  o.drawBox(10 + (millis() / 50) % 100, 54, 6, 6);   // carré qui défile
  o.sendBuffer();
}

void loop() {
  static uint32_t bascule = 0;
  static bool sh = false;
  if (!adresse) {
    Serial.println("Aucun ecran sur GP6/GP7");
    delay(1000);
    return;
  }
  if (bascule == 0 || millis() - bascule > 4000) {
    sh = !sh;
    bascule = millis();
    if (sh) oledSH.begin(); else oledSSD.begin();
    Serial.printf("Ecran 0x%02X, pilote %s\n", adresse, sh ? "SH1106" : "SSD1306");
  }
  if (sh) mire(oledSH, "SH1106"); else mire(oledSSD, "SSD1306");
  delay(30);
}
