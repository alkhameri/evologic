/*
 * EvoLogic - Self-Evolving LED Blink Pattern
 * For Seeed XIAO BLE Sense (nRF52840)
 *
 * This firmware blinks the built-in LED using configurable BLINK_DELAY and
 * DUTY_CYCLE defines. It reports observed timing metrics over Serial so the
 * controller can evaluate performance.
 */

// Default delay (one full cycle) if not overridden by controller
#ifndef BLINK_DELAY
#define BLINK_DELAY 1000
#endif

// Default duty cycle (percentage of time LED is ON in a cycle)
#ifndef DUTY_CYCLE
#define DUTY_CYCLE 50
#endif

const int LED_PIN = LED_BUILTIN;
const unsigned long REPORT_INTERVAL = 5000; // report every 5s

// State for non-blocking blink
unsigned long nextToggle = 0;
bool ledState = false;
unsigned long lastHighTime = 0; // timestamp when LED last turned HIGH

// Metrics
unsigned long lastReport = 0;
unsigned long totalMeasuredDelay = 0;
unsigned long cycleCount = 0;

void setup() {
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  Serial.begin(115200);
  while (!Serial) { ; }

  Serial.println("EvoLogic Firmware Starting (LED blink)");
  Serial.print("Target BLINK_DELAY: "); Serial.println(BLINK_DELAY);
  Serial.print("DUTY_CYCLE: "); Serial.println(DUTY_CYCLE);

  // compute initial timings and schedule first toggle
  unsigned long on_time = (unsigned long)((BLINK_DELAY * (unsigned long)DUTY_CYCLE) / 100UL);
  if (on_time < 1) on_time = 1;
  unsigned long off_time = BLINK_DELAY - on_time;
  nextToggle = millis() + off_time; // start with LED LOW -> schedule first HIGH after off_time
}

void loop() {
  unsigned long now = millis();

  // compute on/off times each loop (in case defines were updated by controller)
  unsigned long on_time = (unsigned long)((BLINK_DELAY * (unsigned long)DUTY_CYCLE) / 100UL);
  if (on_time < 1) on_time = 1;
  unsigned long off_time = (BLINK_DELAY > on_time) ? (BLINK_DELAY - on_time) : 1;

  if (now >= nextToggle) {
    // toggle LED
    ledState = !ledState;
    digitalWrite(LED_PIN, ledState ? HIGH : LOW);

    if (ledState) {
      // just turned HIGH: measure full cycle period from previous HIGH
      if (lastHighTime > 0) {
        unsigned long period = now - lastHighTime;
        totalMeasuredDelay += period;
        cycleCount++;
      }
      lastHighTime = now;
      nextToggle = now + on_time;
    } else {
      // just turned LOW
      nextToggle = now + off_time;
    }
  }

  // reporting
  if (now - lastReport >= REPORT_INTERVAL && cycleCount > 0) {
    float avgMeasured = (float)totalMeasuredDelay / (float)cycleCount;

    Serial.print("{\"target_delay\":");
    Serial.print(BLINK_DELAY);
    Serial.print(",\"measured_delay\":");
    Serial.print(avgMeasured, 2);
    Serial.print(",\"sample_count\":");
    Serial.print(cycleCount);
    Serial.print(",\"duty_cycle\":");
    Serial.print(DUTY_CYCLE);
    Serial.println("}");

    // reset
    totalMeasuredDelay = 0;
    cycleCount = 0;
    lastReport = now;
  }
}