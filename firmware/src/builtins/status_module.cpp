#include "status_module.h"

StatusModule statusModule;

StatusModule::StatusModule() : stateR(0), stateG(0), stateB(0), lastUpdate(0) {}

void StatusModule::onInit() {
    ledDriver.clear();
    ledDriver.show();
    stateR = 0; stateG = 0; stateB = 0;
}

void StatusModule::onUpdate() {
    // Status module is command-driven, no autonomous updates
}

bool StatusModule::onCommand(const JsonObject& cmd) {
    const char* cmdType = cmd["cmd"];
    if (!cmdType) return false;

    if (strcmp(cmdType, "status.green") == 0) {
        ledDriver.setAll(0, 255, 0);
        ledDriver.show();
        stateR = 0; stateG = 255; stateB = 0;
        return true;
    }

    if (strcmp(cmdType, "status.yellow") == 0) {
        ledDriver.setAll(255, 255, 0);
        ledDriver.show();
        stateR = 255; stateG = 255; stateB = 0;
        return true;
    }

    if (strcmp(cmdType, "status.red") == 0) {
        ledDriver.setAll(255, 0, 0);
        ledDriver.show();
        stateR = 255; stateG = 0; stateB = 0;
        return true;
    }

    if (strcmp(cmdType, "status.off") == 0) {
        ledDriver.clear();
        ledDriver.show();
        stateR = 0; stateG = 0; stateB = 0;
        return true;
    }

    if (strcmp(cmdType, "status.blink") == 0) {
        uint8_t r = cmd["r"] | 255;
        uint8_t g = cmd["g"] | 0;
        uint8_t b = cmd["b"] | 0;
        uint32_t speed = cmd["speed"] | 500;
        bool on = (millis() % speed) < (speed / 2);
        if (on) {
            ledDriver.setAll(r, g, b);
        } else {
            ledDriver.clear();
        }
        ledDriver.show();
        return true;
    }

    if (strcmp(cmdType, "brightness.set") == 0) {
        uint8_t brightness = cmd["brightness"] | 128;
        ledDriver.setBrightness(brightness);
        return true;
    }

    return false;
}
