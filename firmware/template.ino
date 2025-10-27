#include <Adafruit_TinyUSB.h>
/*
 * EvoLogic - Self-Evolving LED Blink Pattern
 * For Seeed XIAO BLE Sense (nRF52840)
 * 
 * Measures actual blink timing and reports via Serial for AI feedback loop
 */

// Default delay if not overridden
#ifndef BLINK_DELAY
#define BLINK_DELAY 973
#endif

// Pin definitions for Seeed XIAO BLE Sense
const int LED_PIN = LED_BUILTIN;  // Built-in LED
const unsigned long REPORT_INTERVAL = 5000;  // Report metrics every 5 seconds

// Runtime metrics
unsigned long lastBlink = 0;
unsigned long lastReport = 0;
unsigned long totalMeasuredDelay = 0;
int blinkCount = 0;
bool ledState = false;

void setup() {
  // Initialize LED pin
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  
  // Start serial for metrics reporting
  Serial.begin(115200);
  while (!Serial) {
    ; // Wait for serial port to connect
  }
  
  Serial.println("EvoLogic Firmware Starting");
  Serial.print("Target blink delay: ");
  Serial.println(BLINK_DELAY);
}

void loop() {
  unsigned long currentMillis = millis();
  
  // Handle LED blinking
  if (currentMillis - lastBlink >= BLINK_DELAY) {
    // Measure actual delay
    if (lastBlink > 0) {
      unsigned long measuredDelay = currentMillis - lastBlink;
      totalMeasuredDelay += measuredDelay;
      blinkCount++;
    }
    
    // Toggle LED
    ledState = !ledState;
    digitalWrite(LED_PIN, ledState);
    lastBlink = currentMillis;
  }
  
  // Report metrics every REPORT_INTERVAL
  if (currentMillis - lastReport >= REPORT_INTERVAL && blinkCount > 0) {
    float avgMeasuredDelay = totalMeasuredDelay / (float)blinkCount;
    
    Serial.print("{\"target_delay\":");
    Serial.print(BLINK_DELAY);
    Serial.print(",\"measured_delay\":");
    Serial.print(avgMeasuredDelay);
    Serial.print(",\"sample_count\":");
    Serial.print(blinkCount);
    Serial.println("}");
    
    // Reset metrics for next interval
    totalMeasuredDelay = 0;
    blinkCount = 0;
    lastReport = currentMillis;
  }
}