#ifndef MODULES_H
#define MODULES_H

#include <Arduino.h>
#include <ArduinoJson.h>
#include "config.h"

class AndonModule {
public:
    virtual ~AndonModule() {}
    virtual void onInit() = 0;
    virtual void onUpdate() = 0;
    virtual bool onCommand(const JsonObject& cmd) = 0;
    virtual const char* getName() = 0;
};

class ModuleRegistry {
public:
    ModuleRegistry();

    bool registerModule(AndonModule* module);
    bool unregisterModule(const char* name);
    bool setActive(const char* name);
    AndonModule* getActive() const;
    const char* getActiveName() const;

    void initAll();
    void updateAll();
    bool dispatchCommand(const JsonObject& cmd);
    bool listModules(JsonObject& obj);

    uint8_t getCount() const { return count; }

private:
    AndonModule* modules[MAX_MODULES];
    uint8_t count;
    uint8_t activeIndex;
    bool activeSet;
};

extern ModuleRegistry moduleRegistry;

#endif // MODULES_H
