#ifndef MANUAL_MODULE_H
#define MANUAL_MODULE_H

#include <Arduino.h>
#include <ArduinoJson.h>
#include "modules.h"
#include "leds.h"
#include "effects.h"

typedef enum {
    EFFECT_NONE = 0,
    EFFECT_CHASE,
    EFFECT_BREATHE,
    EFFECT_PULSE,
    EFFECT_STROBE,
    EFFECT_RAINBOW,
    EFFECT_GRADIENT
} EffectType;

typedef struct {
    uint8_t r;
    uint8_t g;
    uint8_t b;
    EffectType effect;
    uint32_t effectStart;
    uint32_t effectSpeed;
    uint8_t effectHueOffset;
    bool ledOverridden;
} RingState;

class ManualModule : public AndonModule {
public:
    ManualModule();
    void onInit() override;
    void onUpdate() override;
    bool onCommand(const JsonObject& cmd) override;
    const char* getName() override { return "manual"; }

private:
    RingState rings[LED_RING_COUNT];

    void applyRingState(uint8_t ring);
    void applyEffect(uint8_t ring, EffectType effect, uint32_t startMs, uint32_t speed, uint8_t hueOffset);
};

extern ManualModule manualModule;

#endif // MANUAL_MODULE_H
