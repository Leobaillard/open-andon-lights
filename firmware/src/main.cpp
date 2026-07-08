#include "config.h"
#include "leds.h"
#include "protocol.h"
#include "modules.h"
#include "effects.h"
#include "builtins/manual_module.h"
#include "builtins/status_module.h"

void setup() {
    delay(500);

    ledDriver.init();
    protocol.init();
    moduleRegistry.registerModule(&manualModule);
    moduleRegistry.registerModule(&statusModule);
    moduleRegistry.initAll();

    protocol.sendResponse("ready", true);
}

void loop() {
    protocol.process();

    if (protocol.hasCommand()) {
        JsonObject cmd = protocol.getCommandDoc().as<JsonObject>();
        const char* cmdType = cmd["cmd"];

        if (!cmdType) {
            protocol.sendError("missing cmd field");
            protocol.clearCommand();
        } else if (strcmp(cmdType, "ping") == 0) {
            protocol.sendResponse("pong", true);
        } else if (strcmp(cmdType, "info") == 0) {
            StaticJsonDocument<256> resp;
            resp["rings"] = LED_RING_COUNT;
            resp["leds_per_ring"] = LED_COUNT_PER_RING;
            resp["brightness"] = ledDriver.getBrightness();
            resp["active_module"] = moduleRegistry.getActiveName();
            char buf[256];
            serializeJson(resp, buf);
            protocol.sendJson(buf);
        } else {
            bool handled = moduleRegistry.dispatchCommand(cmd);
            if (!handled) {
                protocol.sendError("unknown command");
            }
        }
        protocol.clearCommand();
    }

    moduleRegistry.updateAll();
    delay(1);
}
