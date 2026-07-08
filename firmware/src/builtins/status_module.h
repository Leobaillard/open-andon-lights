#ifndef STATUS_MODULE_H
#define STATUS_MODULE_H

#include <Arduino.h>
#include <ArduinoJson.h>
#include "modules.h"
#include "leds.h"
#include "effects.h"

class StatusModule : public AndonModule {
public:
    StatusModule();
    void onInit() override;
    void onUpdate() override;
    bool onCommand(const JsonObject& cmd) override;
    const char* getName() override { return "status"; }

private:
    uint8_t stateR, stateG, stateB;
    uint32_t lastUpdate;
};

extern StatusModule statusModule;

#endif // STATUS_MODULE_H
