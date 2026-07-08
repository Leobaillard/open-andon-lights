#include "leds.h"

LedDriver ledDriver;

LedDriver::LedDriver() : brightness(128) {}

void LedDriver::init() {
    FastLED.addLeds<LED_TYPE, LED_PIN, COLOR_ORDER>(leds, LED_TOTAL);
    FastLED.setBrightness(brightness);
    clear();
    show();
}

void LedDriver::show() {
    FastLED.show();
}

void LedDriver::setBrightness(uint8_t brightness) {
    this->brightness = brightness;
    FastLED.setBrightness(brightness);
}

uint8_t LedDriver::getBrightness() const {
    return brightness;
}

uint16_t LedDriver::getGlobalIndex(uint8_t ring, uint8_t index) const {
    if (ring >= LED_RING_COUNT || index >= LED_COUNT_PER_RING) return 0;
    return ring * LED_COUNT_PER_RING + index;
}

void LedDriver::setLed(uint8_t ring, uint8_t index, uint8_t r, uint8_t g, uint8_t b) {
    uint16_t i = getGlobalIndex(ring, index);
    leds[i] = CRGB(r, g, b);
}

void LedDriver::setLed(uint8_t ring, uint8_t index, CRGB color) {
    uint16_t i = getGlobalIndex(ring, index);
    leds[i] = color;
}

void LedDriver::setRing(uint8_t ring, uint8_t r, uint8_t g, uint8_t b) {
    if (ring >= LED_RING_COUNT) return;
    uint16_t start = ring * LED_COUNT_PER_RING;
    for (uint8_t i = 0; i < LED_COUNT_PER_RING; i++) {
        leds[start + i] = CRGB(r, g, b);
    }
}

void LedDriver::setRing(uint8_t ring, CRGB color) {
    if (ring >= LED_RING_COUNT) return;
    uint16_t start = ring * LED_COUNT_PER_RING;
    for (uint8_t i = 0; i < LED_COUNT_PER_RING; i++) {
        leds[start + i] = color;
    }
}

void LedDriver::setAll(uint8_t r, uint8_t g, uint8_t b) {
    fill_solid(leds, LED_TOTAL, CRGB(r, g, b));
}

void LedDriver::setAll(CRGB color) {
    fill_solid(leds, LED_TOTAL, color);
}

void LedDriver::clear() {
    fill_solid(leds, LED_TOTAL, CRGB::Black);
}

void LedDriver::clearRing(uint8_t ring) {
    if (ring >= LED_RING_COUNT) return;
    uint16_t start = ring * LED_COUNT_PER_RING;
    fill_solid(leds + start, LED_COUNT_PER_RING, CRGB::Black);
}

CRGB LedDriver::getLed(uint8_t ring, uint8_t index) const {
    uint16_t i = getGlobalIndex(ring, index);
    return leds[i];
}

CRGB LedDriver::getLedAt(uint16_t index) const {
    if (index >= LED_TOTAL) return CRGB::Black;
    return leds[index];
}
