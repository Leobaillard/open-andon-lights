#include "modules.h"

ModuleRegistry moduleRegistry;

ModuleRegistry::ModuleRegistry() : count(0), activeIndex(0), activeSet(false) {}

bool ModuleRegistry::registerModule(AndonModule* module) {
    if (count >= MAX_MODULES) return false;
    modules[count] = module;
    count++;
    if (!activeSet) {
        activeIndex = 0;
        activeSet = true;
    }
    return true;
}

bool ModuleRegistry::unregisterModule(const char* name) {
    for (uint8_t i = 0; i < count; i++) {
        if (strcmp(modules[i]->getName(), name) == 0) {
            for (uint8_t j = i; j < count - 1; j++) {
                modules[j] = modules[j + 1];
            }
            count--;
            if (activeIndex >= count) activeIndex = 0;
            return true;
        }
    }
    return false;
}

bool ModuleRegistry::setActive(const char* name) {
    for (uint8_t i = 0; i < count; i++) {
        if (strcmp(modules[i]->getName(), name) == 0) {
            activeIndex = i;
            return true;
        }
    }
    return false;
}

AndonModule* ModuleRegistry::getActive() const {
    if (activeSet && activeIndex < count) return modules[activeIndex];
    return NULL;
}

const char* ModuleRegistry::getActiveName() const {
    if (activeSet && activeIndex < count) return modules[activeIndex]->getName();
    return "none";
}

void ModuleRegistry::initAll() {
    for (uint8_t i = 0; i < count; i++) {
        modules[i]->onInit();
    }
}

void ModuleRegistry::updateAll() {
    AndonModule* active = getActive();
    if (active) active->onUpdate();
}

bool ModuleRegistry::dispatchCommand(const JsonObject& cmd) {
    const char* cmdType = cmd["cmd"];
    if (!cmdType) return false;

    if (strcmp(cmdType, "module.set") == 0) {
        const char* name = cmd["name"];
        if (name) {
            bool found = setActive(name);
            if (found) {
                AndonModule* active = getActive();
                if (active) active->onInit();
            }
            return found;
        }
        return false;
    }

    AndonModule* active = getActive();
    if (active) return active->onCommand(cmd);
    return false;
}

bool ModuleRegistry::listModules(JsonObject& obj) {
    JsonArray arr = obj.createNestedArray("modules");
    for (uint8_t i = 0; i < count; i++) {
        arr.add(modules[i]->getName());
    }
    obj["active"] = getActiveName();
    return true;
}
