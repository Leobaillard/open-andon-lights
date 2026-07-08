#ifndef LEDS_H
#define LEDS_H

#include <Arduino.h>
#include <FastLED.h>
#include "config.h"

class LedDriver {
public:
    LedDriver();

    void init();
    void show();
    void setBrightness(uint8_t brightness);
    uint8_t getBrightness() const;

    void setLed(uint8_t ring, uint8_t index, uint8_t r, uint8_t g, uint8_t b);
    void setLed(uint8_t ring, uint8_t index, CRGB color);
    void setRing(uint8_t ring, uint8_t r, uint8_t g, uint8_t b);
    void setRing(uint8_t ring, CRGB color);
    void setAll(uint8_t r, uint8_t g, uint8_t b);
    void setAll(CRGB color);
    void clear();
    void clearRing(uint8_t ring);

    CRGB getLed(uint8_t ring, uint8_t index) const;
    CRGB getLedAt(uint16_t index) const;

    uint8_t getRingCount() const { return LED_RING_COUNT; }
    uint8_t getLedCountPerRing() const { return LED_COUNT_PER_RING; }
    uint16_t getTotalLedCount() const { return LED_TOTAL; }

    uint16_t getGlobalIndex(uint8_t ring, uint8_t index) const;

private:
    CRGB leds[LED_TOTAL];
    uint8_t brightness;
};

// Global LED driver instance
extern LedDriver ledDriver;

#endif // LEDS_H
