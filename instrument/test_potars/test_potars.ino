/*
  ptg82 Simu shield — test des 2 potentiomètres de l'instrument (RP2040-Zero)
    écran SH1106 : SDA -> GP6, SCK -> GP7 (I2C1 matériel = Wire1)
    potentiomètre SÉLECTEUR : curseur -> GP26   RÉGLAGE : curseur -> GP27
    (pattes extérieures : 3V3 et GND)

  Écran : valeur de chaque molette (0..4095 et %), barre, mini et maxi atteints.
  En tournant chaque molette d'une butée à l'autre, on doit obtenir mini ≈ 0 et maxi ≈ 4095.
  LED de la carte : rouge = SÉLECTEUR, bleu = RÉGLAGE (intensité suivant la molette).
  Moniteur série (115200) : les mêmes valeurs, 5 fois par seconde.
*/
#include <Wire.h>
#include <U8g2lib.h>
#include <hardware/pio.h>
#include <hardware/clocks.h>

struct Molette {
  const char *nom;
  uint8_t pin;
  int valeur, mini, maxi;
};

const uint8_t PIN_SELECTEUR = 26, PIN_REGLAGE = 27;
U8G2_SH1106_128X64_NONAME_F_2ND_HW_I2C ecran(U8G2_R0, U8X8_PIN_NONE);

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

Molette sel = {"SELECTEUR", PIN_SELECTEUR, 0, 4095, 0}, reg = {"REGLAGE", PIN_REGLAGE, 0, 4095, 0};

void lire(Molette &m) {
  uint32_t somme = 0;
  for (int i = 0; i < 16; i++) somme += analogRead(m.pin);   // moyenne : lecture stable
  m.valeur = somme / 16;
  if (m.valeur < m.mini) m.mini = m.valeur;
  if (m.valeur > m.maxi) m.maxi = m.valeur;
}

void afficher(int y, const Molette &m) {
  ecran.setFont(u8g2_font_6x10_tf);
  ecran.setCursor(0, y);
  ecran.printf("%-9s %4d %3d%%", m.nom, m.valeur, (m.valeur * 100 + 2047) / 4095);
  ecran.drawFrame(0, y + 3, 128, 8);
  ecran.drawBox(2, y + 5, (m.valeur * 124L) / 4095, 4);
  ecran.setCursor(0, y + 20);
  ecran.printf("min %4d  max %4d", m.mini, m.maxi);
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  Wire1.setSDA(6);
  Wire1.setSCL(7);
  ecran.begin();
}

void loop() {
  static uint32_t dernierSerie = 0;
  lire(sel);
  lire(reg);
  led(sel.valeur / 128, 0, reg.valeur / 128);   // 0..31

  ecran.clearBuffer();
  afficher(9, sel);
  afficher(41, reg);
  ecran.sendBuffer();

  if (millis() - dernierSerie > 200) {
    dernierSerie = millis();
    Serial.printf("SELECTEUR %4d (min %4d max %4d) | REGLAGE %4d (min %4d max %4d)\n",
                  sel.valeur, sel.mini, sel.maxi, reg.valeur, reg.mini, reg.maxi);
  }
  delay(20);
}
