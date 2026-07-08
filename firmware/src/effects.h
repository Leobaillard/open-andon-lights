#ifndef EFFECTS_H
#define EFFECTS_H

#include <Arduino.h>
#include <FastLED.h>
#include "leds.h"

class Effects {
public:
    static void chase(LedDriver& leds, uint8_t ring, CRGB color,
                      uint8_t position, uint8_t length = 3);

    static void breathe(LedDriver& leds, uint8_t ring, CRGB color,
                        uint32_t startMs, uint32_t periodMs = 2000);

    static void pulse(LedDriver& leds, uint8_t ring, CRGB color,
                      uint32_t startMs, uint32_t periodMs = 500,
                      uint8_t maxBrightness = 255);

    static void strobe(LedDriver& leds, uint8_t ring, CRGB color,
                       uint32_t startMs, uint32_t periodMs = 150);

    static void rainbow(LedDriver& leds, uint8_t ring,
                        uint32_t startMs, uint8_t speed = 10,
                        uint8_t hueOffset = 0);

    static void gradient(LedDriver& leds, uint8_t ring, CRGB color1, CRGB color2);

    static uint8_t mapIntensity(float value, float minVal, float maxVal);
};

#endif // EFFECTS_H
