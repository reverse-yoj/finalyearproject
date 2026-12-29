// BlinkTalk bedside unit (Module 4)
// ESP32 DevKit + active buzzer (GPIO 25) + red LED (GPIO 26) + button (GPIO 27 to GND)
//
// Addresses the laptop calls:
//   /alert?id=123  start buzzer and LED      /status  what is happening now
//   /clear         stop (acknowledged on the laptop)
// Serial Monitor at 115200 baud: type a = test alert, c = clear, s = status

#include <WiFi.h>
#include <WebServer.h>

#if __has_include("secrets.h")
#include "secrets.h"
#else  // no secrets.h: use the Wokwi simulator's Wi-Fi
#define WIFI_NAME "Wokwi-GUEST"
#define WIFI_PASSWORD ""
#endif

const int BUZZER_PIN = 25;
const int LED_PIN = 26;
const int BUTTON_PIN = 27;
const unsigned long BEEP_MS = 300;
const unsigned long DEBOUNCE_MS = 40;

enum State { IDLE, ALERTING, ACKNOWLEDGED };
State state = IDLE;
unsigned long alertId = 0;
unsigned long lastToggle = 0;
bool outputOn = false;

int lastReading = HIGH;
int buttonLevel = HIGH;
unsigned long lastChange = 0;
bool wasConnected = false;

WebServer server(80);

void setOutputs(bool on) {
  outputOn = on;
  digitalWrite(BUZZER_PIN, on ? HIGH : LOW);
  digitalWrite(LED_PIN, on ? HIGH : LOW);
}

void setState(State next) {
  state = next;
  lastToggle = millis();
  setOutputs(next == ALERTING);
}

String statusJson() {
  const char* name = state == ALERTING ? "alerting" : state == ACKNOWLEDGED ? "acknowledged" : "idle";
  return String("{\"state\":\"") + name + "\",\"id\":" + alertId + "}";
}

void sendStatus() {
  server.send(200, "application/json", statusJson());
}

void handleAlert() {
  alertId = strtoul(server.arg("id").c_str(), nullptr, 10);
  setState(ALERTING);
  Serial.println("ALERT " + String(alertId));
  sendStatus();
}

void handleClear() {
  setState(IDLE);
  Serial.println("Cleared");
  sendStatus();
}

void checkButton() {
  int reading = digitalRead(BUTTON_PIN);
  if (reading != lastReading) {
    lastReading = reading;
    lastChange = millis();
  }
  if (millis() - lastChange < DEBOUNCE_MS || reading == buttonLevel) return;
  buttonLevel = reading;
  if (buttonLevel == LOW && state == ALERTING) {  // pressed
    setState(ACKNOWLEDGED);
    Serial.println("Nurse acknowledged");
  }
}

void checkSerial() {
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == 'a') { setState(ALERTING); Serial.println("Test alert"); }
  if (c == 'c') { setState(IDLE); Serial.println("Cleared"); }
  if (c == 's') Serial.println(statusJson() + "  address: http://" + WiFi.localIP().toString());
}

void checkWifi() {  // the ESP32 reconnects by itself; this only reports it
  bool connected = WiFi.status() == WL_CONNECTED;
  if (connected && !wasConnected) {
    Serial.println("Wi-Fi connected. Put this line in the laptop's .env file:");
    Serial.println("ESP32_URL=http://" + WiFi.localIP().toString());
  } else if (!connected && wasConnected) {
    Serial.println("Wi-Fi lost, reconnecting...");
  }
  wasConnected = connected;
}

void setup() {
  Serial.begin(115200);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(LED_PIN, OUTPUT);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  setOutputs(true);  // short self-test: one beep and flash
  delay(150);
  setOutputs(false);

  Serial.println("\nBlinkTalk bedside unit. Connecting to Wi-Fi...");
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);  // answer the laptop quickly
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_NAME, WIFI_PASSWORD);

  server.on("/alert", handleAlert);
  server.on("/clear", handleClear);
  server.on("/status", sendStatus);
  server.onNotFound([]() { server.send(404, "application/json", "{\"error\":\"not found\"}"); });
  server.begin();
}

void loop() {
  server.handleClient();
  checkButton();
  checkSerial();
  checkWifi();
  if (state == ALERTING && millis() - lastToggle >= BEEP_MS) {
    lastToggle = millis();
    setOutputs(!outputOn);
  }
  delay(2);
}
