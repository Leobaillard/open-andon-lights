#include "protocol.h"

Protocol protocol;

Protocol::Protocol() : readPos(0), commandAvailable(false) {
    resetReadBuffer();
}

void Protocol::init() {
    Serial.begin(SERIAL_BAUD);
    while (!Serial) {
        delay(10);
    }
    resetReadBuffer();
}

void Protocol::process() {
    while (Serial.available() > 0) {
        char c = Serial.read();
        if (c == '\n' || c == '\r') {
            if (readPos > 0) {
                readBuffer[readPos] = '\0';
                onLineComplete(readBuffer);
                resetReadBuffer();
            }
        } else if (readPos < CMD_BUFFER_SIZE - 1) {
            readBuffer[readPos++] = c;
        }
    }
}

void Protocol::onLineComplete(const char* line) {
    DeserializationError error = deserializeJson(cmdDoc, line);
    if (error == DeserializationError::Ok && cmdDoc.is<JsonObject>()) {
        commandAvailable = true;
    }
}

void Protocol::resetReadBuffer() {
    readPos = 0;
    readBuffer[0] = '\0';
}

bool Protocol::hasCommand() const {
    return commandAvailable;
}

 StaticJsonDocument<CMD_BUFFER_SIZE>& Protocol::getCommandDoc() {
    return cmdDoc;
  }

void Protocol::clearCommand() {
    commandAvailable = false;
    cmdDoc.clear();
}

bool Protocol::sendResponse(const char* key, const char* value) {
    StaticJsonDocument<RESPONSE_BUFFER_SIZE> doc;
    doc[key] = value;
    char buf[RESPONSE_BUFFER_SIZE];
    size_t len = serializeJson(doc, buf);
    if (len > 0) {
        Serial.write(buf, len);
        Serial.write('\n');
        return true;
    }
    return false;
}

bool Protocol::sendResponse(const char* key, int value) {
    StaticJsonDocument<RESPONSE_BUFFER_SIZE> doc;
    doc[key] = value;
    char buf[RESPONSE_BUFFER_SIZE];
    size_t len = serializeJson(doc, buf);
    if (len > 0) {
        Serial.write(buf, len);
        Serial.write('\n');
        return true;
    }
    return false;
}

bool Protocol::sendResponse(const char* key, float value) {
    StaticJsonDocument<RESPONSE_BUFFER_SIZE> doc;
    doc[key] = value;
    char buf[RESPONSE_BUFFER_SIZE];
    size_t len = serializeJson(doc, buf);
    if (len > 0) {
        Serial.write(buf, len);
        Serial.write('\n');
        return true;
    }
    return false;
}

bool Protocol::sendResponse(const char* key, bool value) {
    StaticJsonDocument<RESPONSE_BUFFER_SIZE> doc;
    doc[key] = value;
    char buf[RESPONSE_BUFFER_SIZE];
    size_t len = serializeJson(doc, buf);
    if (len > 0) {
        Serial.write(buf, len);
        Serial.write('\n');
        return true;
    }
    return false;
}

bool Protocol::sendJson(const char* json) {
    Serial.write(json);
    Serial.write('\n');
    return true;
}

bool Protocol::sendError(const char* message) {
    StaticJsonDocument<RESPONSE_BUFFER_SIZE> doc;
    doc["ok"] = false;
    doc["error"] = message;
    char buf[RESPONSE_BUFFER_SIZE];
    size_t len = serializeJson(doc, buf);
    if (len > 0) {
        Serial.write(buf, len);
        Serial.write('\n');
        return true;
    }
    return false;
}
