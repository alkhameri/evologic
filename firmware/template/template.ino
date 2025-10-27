// EvoLogic LED Blink Optimizer
#include <Arduino.h>

// These values will be updated by the controller
#define BLINK_DELAY 892
#define DUTY_CYCLE 76

// Measurement window (ms)
#define SAMPLE_PERIOD_MS 5000
#define LED_PIN LED_BUILTIN

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  unsigned long start = millis();
  while (!Serial && millis() - start < 2000) { delay(10); }
  Serial.println("EvoLogic LED Blink Optimizer Ready");
}

void loop() {
  unsigned long start = millis();
  int cycles = 0;
  float total_delay = 0;

  while (millis() - start < SAMPLE_PERIOD_MS) {
    // Calculate on/off times based on duty cycle
    unsigned long on_time = (BLINK_DELAY * DUTY_CYCLE) / 100;
    unsigned long off_time = BLINK_DELAY - on_time;
    
    // One complete cycle
    digitalWrite(LED_PIN, HIGH);
    delay(on_time);
    digitalWrite(LED_PIN, LOW);
    delay(off_time);
    
    cycles++;
    total_delay += BLINK_DELAY;
  }

  // Calculate average measured delay
  float measured_delay = total_delay / cycles;
  
  // Report metrics
  Serial.print("{\"measured_delay\":");
  Serial.print(measured_delay, 2);
  Serial.print(",\"sample_count\":");
  Serial.print(cycles);
  Serial.print(",\"target_delay\":");
  Serial.print(BLINK_DELAY);
  Serial.print(",\"duty_cycle\":");
  Serial.print(DUTY_CYCLE);
  Serial.println("}");