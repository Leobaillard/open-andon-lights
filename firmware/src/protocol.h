#ifndef PROTOCOL_H
#define PROTOCOL_H

#include <Arduino.h>
#include <ArduinoJson.h>
#include "config.h"

class Protocol {
public:
    Protocol();

    void init();
    void process();

    bool sendResponse(const char* key, const char* value);
    bool sendResponse(const char* key, int value);
    bool sendResponse(const char* key, float value);
    bool sendResponse(const char* key, bool value);
    bool sendJson(const char* json);
    bool sendError(const char* message);

    bool hasCommand() const;
    StaticJsonDocument<CMD_BUFFER_SIZE>& getCommandDoc();
    void clearCommand();

private:
    StaticJsonDocument<CMD_BUFFER_SIZE> cmdDoc;
    char readBuffer[CMD_BUFFER_SIZE];
    int readPos;
    bool commandAvailable;

    void onLineComplete(const char* line);
    void resetReadBuffer();
};

extern Protocol protocol;

#endif // PROTOCOL_H
