#include "manual_module.h"

ManualModule manualModule;

ManualModule::ManualModule() {
    for (uint8_t i = 0; i < LED_RING_COUNT; i++) {
        rings[i] = {0, 0, 0, EFFECT_NONE, 0, 100, 0, false};
    }
}

void ManualModule::onInit() {
    for (uint8_t i = 0; i < LED_RING_COUNT; i++) {
        rings[i] = {0, 0, 0, EFFECT_NONE, 0, 100, 0, false};
        ledDriver.clearRing(i);
    }
    ledDriver.show();
}

void ManualModule::onUpdate() {
    for (uint8_t i = 0; i < LED_RING_COUNT; i++) {
        applyRingState(i);
    }
    ledDriver.show();
}

void ManualModule::applyRingState(uint8_t ring) {
    if (ring >= LED_RING_COUNT) return;
    if (rings[ring].ledOverridden) return;
    if (rings[ring].effect == EFFECT_NONE) {
        ledDriver.setRing(ring, rings[ring].r, rings[ring].g, rings[ring].b);
    } else {
        applyEffect(ring, rings[ring].effect, rings[ring].effectStart,
                    rings[ring].effectSpeed, rings[ring].effectHueOffset);
    }
}

void ManualModule::applyEffect(uint8_t ring, EffectType effect, uint32_t startMs,
                                uint32_t speed, uint8_t hueOffset) {
    CRGB color(rings[ring].r, rings[ring].g, rings[ring].b);
    switch (effect) {
        case EFFECT_CHASE:
            Effects::chase(ledDriver, ring, color, (millis() / speed) % 12, 3);
            break;
        case EFFECT_BREATHE:
            Effects::breathe(ledDriver, ring, color, startMs, speed);
            break;
        case EFFECT_PULSE:
            Effects::pulse(ledDriver, ring, color, startMs, speed);
            break;
        case EFFECT_STROBE:
            Effects::strobe(ledDriver, ring, color, startMs, speed);
            break;
        case EFFECT_RAINBOW:
            Effects::rainbow(ledDriver, ring, startMs, 256 / speed, hueOffset);
            break;
        case EFFECT_GRADIENT:
            Effects::gradient(ledDriver, ring, color,
                              CRGB(rings[ring].g, rings[ring].b, rings[ring].r));
            break;
        default:
            ledDriver.setRing(ring, color);
            break;
    }
}

bool ManualModule::onCommand(const JsonObject& cmd) {
    const char* cmdType = cmd["cmd"];
    if (!cmdType) return false;

    if (strcmp(cmdType, "led.set") == 0) {
        uint8_t ring = cmd["ring"] | 0;
        uint8_t index = cmd["index"] | 0;
        uint8_t r = cmd["r"] | 0;
        uint8_t g = cmd["g"] | 0;
        uint8_t b = cmd["b"] | 0;
        if (ring < LED_RING_COUNT && index < LED_COUNT_PER_RING) {
            rings[ring].ledOverridden = true;
            ledDriver.setLed(ring, index, r, g, b);
        }
        return true;
    }

    if (strcmp(cmdType, "ring.set") == 0) {
        uint8_t ring = cmd["ring"] | 0;
        uint8_t r = cmd["r"] | 0;
        uint8_t g = cmd["g"] | 0;
        uint8_t b = cmd["b"] | 0;
        if (ring < LED_RING_COUNT) {
            rings[ring].r = r;
            rings[ring].g = g;
            rings[ring].b = b;
            rings[ring].ledOverridden = false;
            applyRingState(ring);
            ledDriver.show();
        }
        return true;
    }

    if (strcmp(cmdType, "ring.clear") == 0) {
        uint8_t ring = cmd["ring"] | 0;
        if (ring < LED_RING_COUNT) {
            rings[ring] = {0, 0, 0, EFFECT_NONE, 0, 100, 0, false};
            ledDriver.clearRing(ring);
            ledDriver.show();
        }
        return true;
    }

    if (strcmp(cmdType, "ring.effect") == 0) {
        uint8_t ring = cmd["ring"] | 0;
        if (ring >= LED_RING_COUNT) return true;
        const char* effectName = cmd["effect"];
        EffectType effect = EFFECT_NONE;
        if (effectName) {
            if (strcmp(effectName, "chase") == 0) effect = EFFECT_CHASE;
            else if (strcmp(effectName, "breathe") == 0) effect = EFFECT_BREATHE;
            else if (strcmp(effectName, "pulse") == 0) effect = EFFECT_PULSE;
            else if (strcmp(effectName, "strobe") == 0) effect = EFFECT_STROBE;
            else if (strcmp(effectName, "rainbow") == 0) effect = EFFECT_RAINBOW;
            else if (strcmp(effectName, "gradient") == 0) effect = EFFECT_GRADIENT;
            else if (strcmp(effectName, "none") == 0) effect = EFFECT_NONE;
        }
        EffectType prevEffect = rings[ring].effect;
        rings[ring].effect = effect;
        rings[ring].effectSpeed = cmd["speed"] | 100;
        rings[ring].effectHueOffset = cmd["hue_offset"] | 0;
        if (prevEffect != effect)
            rings[ring].effectStart = millis();
        return true;
    }

    if (strcmp(cmdType, "brightness.set") == 0) {
        uint8_t brightness = cmd["brightness"] | 128;
        ledDriver.setBrightness(brightness);
        return true;
    }

    if (strcmp(cmdType, "all.set") == 0) {
        uint8_t r = cmd["r"] | 0;
        uint8_t g = cmd["g"] | 0;
        uint8_t b = cmd["b"] | 0;
        ledDriver.setAll(r, g, b);
        ledDriver.show();
        for (uint8_t i = 0; i < LED_RING_COUNT; i++) {
            rings[i].r = r;
            rings[i].g = g;
            rings[i].b = b;
            rings[i].effect = EFFECT_NONE;
            rings[i].ledOverridden = false;
        }
        return true;
    }

    if (strcmp(cmdType, "all.clear") == 0) {
        ledDriver.clear();
        ledDriver.show();
        for (uint8_t i = 0; i < LED_RING_COUNT; i++) {
            rings[i] = {0, 0, 0, EFFECT_NONE, 0, 100, 0, false};
        }
        return true;
    }

    return false;
}
