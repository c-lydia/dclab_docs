#include <Arduino.h>
#include <ESP_I2S.h>

I2SClass audio;
constexpr uint32_t SAMPLE_RATE = 16000;
constexpr size_t FRAMES = 128;
int16_t pcm[FRAMES * 2];  // Interleaved left, right; 16-bit slots.
bool ready = false;
uint32_t phase = 0;

void setup() {
  Serial.begin(115200);
  audio.setPins(26, 25, 27);  // BCLK, WS, DOUT; no DIN or MCLK.
  ready = audio.begin(I2S_MODE_STD, SAMPLE_RATE,
                      I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO);
  Serial.println(ready ? "I2S: 16 kHz stereo, 1 kHz test tone"
                       : "I2S init failed");
}

void loop() {
  if (!ready) return;
  for (size_t i = 0; i < FRAMES; ++i) {
    const int16_t value = (phase < 8) ? 1000 : -1000;
    pcm[2 * i] = value;
    pcm[2 * i + 1] = value;
    phase = (phase + 1) % 16;
  }
  // Writes can wait for DMA space. Run audio in its own task in a robot.
  const uint8_t *bytes = reinterpret_cast<const uint8_t *>(pcm);
  size_t offset = 0;
  while (offset < sizeof(pcm)) {
    const size_t written = audio.write(bytes + offset, sizeof(pcm) - offset);
    if (written == 0) {
      Serial.println("I2S write failed; restart after checking configuration");
      ready = false;
      return;
    }
    offset += written;
  }
}
