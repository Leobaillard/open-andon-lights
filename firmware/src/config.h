#ifndef CONFIG_H
#define CONFIG_H

#include <Arduino.h>

// Hardware configuration
#ifndef LED_PIN
#define LED_PIN 5
#endif

#ifndef LED_COUNT_PER_RING
#define LED_COUNT_PER_RING 12
#endif

#ifndef LED_RING_COUNT
#define LED_RING_COUNT 3
#endif

#ifndef SERIAL_BAUD
#define SERIAL_BAUD 115200
#endif

#define LED_TOTAL (LED_COUNT_PER_RING * LED_RING_COUNT)

// LED type
#define LED_TYPE WS2812B
#define COLOR_ORDER GRB

// Serial protocol
#define CMD_BUFFER_SIZE 512
#define RESPONSE_BUFFER_SIZE 512

// Module system
#define MAX_MODULES 8
#define MODULE_UPDATE_INTERVAL 10

// Effect speeds (milliseconds)
#define EFFECT_CHASE_DEFAULT 100
#define EFFECT_BREATHE_DEFAULT 2000
#define EFFECT_PULSE_DEFAULT 500
#define EFFECT_STROBE_DEFAULT 150

#endif // CONFIG_H
