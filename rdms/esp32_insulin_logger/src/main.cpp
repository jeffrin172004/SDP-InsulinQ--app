/**
 * RDMS ESP32 Insulin Injection Logger
 * =====================================
 * Detects insulin injection events via a button press (or flow sensor)
 * and reports them to the Django REST API backend.
 *
 * Hardware:
 *   - ESP32 Dev Board (any variant)
 *   - Push button on GPIO 5 (active LOW, internal pull-up)
 *   - Built-in LED for status feedback
 *
 * Configuration:
 *   Edit the CONFIG section below before flashing.
 */

#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <time.h>

// ═══════════════════════════════════════════
//  CONFIG — Edit these before flashing
// ═══════════════════════════════════════════
const char* WIFI_SSID      = "YourWiFiSSID";
const char* WIFI_PASSWORD  = "YourWiFiPassword";
const char* BACKEND_URL    = "https://your-backend.onrender.com/api/insulin/log/";
const char* DEVICE_API_KEY = "your-64-char-hex-device-api-key-from-django-admin";
const char* DEVICE_ID      = "pump_01";
const int   PATIENT_ID     = 1;
const float DEFAULT_DOSE   = 4.5;   // Units — replace with actual dose sensor reading

// GPIO pins
const int INJECT_PIN = 5;   // Button / flow sensor (active LOW)
const int LED_PIN    = 2;   // Built-in LED (GPIO 2 on most ESP32 boards)

// NTP for accurate timestamps
const char* NTP_SERVER = "pool.ntp.org";
const long  GMT_OFFSET = 0;        // UTC
const int   DST_OFFSET = 0;
// ═══════════════════════════════════════════

bool wifiConnected = false;

// ─── WiFi ──────────────────────────────────
void connectWiFi() {
  Serial.printf("Connecting to WiFi: %s", WIFI_SSID);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 30) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  if (WiFi.status() == WL_CONNECTED) {
    wifiConnected = true;
    Serial.printf("\n✓ Connected! IP: %s\n", WiFi.localIP().toString().c_str());
  } else {
    Serial.println("\n✗ WiFi connection failed. Will retry.");
  }
}

// ─── NTP Timestamp ─────────────────────────
String getISO8601Timestamp() {
  struct tm timeinfo;
  if (!getLocalTime(&timeinfo)) {
    return "";  // Backend will use server time
  }
  char buf[30];
  strftime(buf, sizeof(buf), "%Y-%m-%dT%H:%M:%S", &timeinfo);
  return String(buf);
}

// ─── LED Feedback ──────────────────────────
void blinkLED(int times, int ms = 150) {
  for (int i = 0; i < times; i++) {
    digitalWrite(LED_PIN, HIGH);
    delay(ms);
    digitalWrite(LED_PIN, LOW);
    delay(ms);
  }
}

// ─── HTTP POST to Django API ───────────────
bool sendInsulinLog(float doseUnits) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi disconnected. Reconnecting...");
    connectWiFi();
    if (!wifiConnected) return false;
  }

  HTTPClient http;
  http.begin(BACKEND_URL);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-API-Key", DEVICE_API_KEY);
  http.setTimeout(10000);  // 10 second timeout

  // Build JSON payload
  StaticJsonDocument<256> doc;
  doc["device_id"]  = DEVICE_ID;
  doc["patient_id"] = PATIENT_ID;
  doc["dose_units"] = doseUnits;
  String ts = getISO8601Timestamp();
  if (ts.length() > 0) {
    doc["timestamp"] = ts;
  }

  String payload;
  serializeJson(doc, payload);

  Serial.printf("Sending: %s\n", payload.c_str());

  int httpCode = http.POST(payload);
  String response = http.getString();
  http.end();

  Serial.printf("HTTP %d: %s\n", httpCode, response.c_str());

  return httpCode == 201;
}

// ─── Setup ─────────────────────────────────
void setup() {
  Serial.begin(115200);
  delay(500);

  pinMode(INJECT_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  Serial.println("\n╔══════════════════════════════╗");
  Serial.println("║  RDMS ESP32 Insulin Logger   ║");
  Serial.println("╚══════════════════════════════╝");
  Serial.printf("Device ID: %s | Patient ID: %d\n\n", DEVICE_ID, PATIENT_ID);

  connectWiFi();

  if (wifiConnected) {
    // Sync time via NTP
    configTime(GMT_OFFSET, DST_OFFSET, NTP_SERVER);
    Serial.println("NTP time sync done.");
    blinkLED(3, 100);  // 3 quick blinks = ready
  }

  Serial.println("Ready. Waiting for injection event...");
}

// ─── Main Loop ─────────────────────────────
void loop() {
  // Re-check WiFi health
  if (WiFi.status() != WL_CONNECTED) {
    wifiConnected = false;
    Serial.println("[WARN] WiFi lost. Reconnecting...");
    connectWiFi();
  }

  // Detect injection (button press = LOW)
  if (digitalRead(INJECT_PIN) == LOW) {
    delay(50);  // Debounce
    if (digitalRead(INJECT_PIN) == LOW) {
      float dose = DEFAULT_DOSE;
      // TODO: Replace DEFAULT_DOSE with actual dose sensor reading
      // e.g., dose = readFlowSensor();

      Serial.printf("\n[INJECT] Detected: %.1f units\n", dose);
      digitalWrite(LED_PIN, HIGH);  // LED on while sending

      bool success = sendInsulinLog(dose);

      digitalWrite(LED_PIN, LOW);

      if (success) {
        Serial.println("[OK] Injection logged successfully.");
        blinkLED(3, 200);  // 3 slow blinks = success
      } else {
        Serial.println("[ERR] Failed to log injection!");
        // Fast blink = error
        for (int i = 0; i < 6; i++) {
          digitalWrite(LED_PIN, HIGH); delay(100);
          digitalWrite(LED_PIN, LOW);  delay(100);
        }
      }

      // Wait for button release to prevent double-trigger
      while (digitalRead(INJECT_PIN) == LOW) delay(10);
      delay(500);
    }
  }

  delay(50);  // Small delay to avoid busy-loop
}
