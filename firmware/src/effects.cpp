#include "effects.h"

void Effects::chase(LedDriver& driver, uint8_t ring, CRGB color,
                    uint8_t position, uint8_t length) {
    if (ring >= driver.getRingCount()) return;
    uint8_t count = driver.getLedCountPerRing();

    for (uint8_t i = 0; i < count; i++) {
        uint8_t dist = (i + count - position) % count;
        if (dist < length) {
            uint8_t fade = 255 - (255 / length) * dist;
            driver.setLed(ring, i, color.red * fade / 255,
                              color.green * fade / 255,
                              color.blue * fade / 255);
        } else {
            driver.setLed(ring, i, 0, 0, 0);
        }
    }
}

void Effects::breathe(LedDriver& driver, uint8_t ring, CRGB color,
                      uint32_t startMs, uint32_t periodMs) {
    if (ring >= driver.getRingCount()) return;
    uint32_t elapsed = millis() - startMs;
    uint32_t phase = elapsed % periodMs;
    uint8_t intensity;
    if (phase < periodMs / 2) {
        intensity = map(phase, 0, periodMs / 2, 0, 255);
    } else {
        intensity = map(phase, periodMs / 2, periodMs, 255, 0);
    }
    CRGB faded = color;
    faded.nscale8(intensity);
    driver.setRing(ring, faded);
}

void Effects::pulse(LedDriver& driver, uint8_t ring, CRGB color,
                    uint32_t startMs, uint32_t periodMs, uint8_t maxBrightness) {
    if (ring >= driver.getRingCount()) return;
    uint32_t elapsed = millis() - startMs;
    uint32_t phase = elapsed % periodMs;
    uint8_t intensity = map(phase, 0, periodMs, 0, maxBrightness);
    intensity = constrain(intensity, 0, 255);
    CRGB faded = color;
    faded.nscale8(intensity);
    driver.setRing(ring, faded);
}

void Effects::strobe(LedDriver& driver, uint8_t ring, CRGB color,
                     uint32_t startMs, uint32_t periodMs) {
    if (ring >= driver.getRingCount()) return;
    uint32_t elapsed = millis() - startMs;
    uint32_t phase = elapsed % periodMs;
    CRGB out = (phase < periodMs / 2) ? color : CRGB::Black;
    driver.setRing(ring, out);
}

void Effects::rainbow(LedDriver& driver, uint8_t ring,
                      uint32_t startMs, uint8_t speed, uint8_t hueOffset) {
    if (ring >= driver.getRingCount()) return;
    uint8_t count = driver.getLedCountPerRing();
    uint32_t elapsed = millis() - startMs;
    uint8_t baseHue = (elapsed / speed + hueOffset) % 256;

    for (uint8_t i = 0; i < count; i++) {
        uint8_t hue = (baseHue + (i * 256 / count)) % 256;
        driver.setLed(ring, i, CHSV(hue, 255, 255));
    }
}

void Effects::gradient(LedDriver& driver, uint8_t ring, CRGB color1, CRGB color2) {
    if (ring >= driver.getRingCount()) return;
    uint8_t count = driver.getLedCountPerRing();
    for (uint8_t i = 0; i < count; i++) {
        uint8_t t = map(i, 0, count - 1, 0, 255);
        driver.setLed(ring, i, CRGB(
            color1.red + (color2.red - color1.red) * t / 255,
            color1.green + (color2.green - color1.green) * t / 255,
            color1.blue + (color2.blue - color1.blue) * t / 255
        ));
    }
}

uint8_t Effects::mapIntensity(float value, float minVal, float maxVal) {
    if (value <= minVal) return 0;
    if (value >= maxVal) return 255;
    return (uint8_t)((value - minVal) / (maxVal - minVal) * 255);
}
