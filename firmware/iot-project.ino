// ======================================================================
// ZeroTrustGuard grp3 - PHYSICAL ESP32 NODE (sensor01)
// Local tamper indication + mTLS MQTT telemetry to Mosquitto on VM gateway
//
// 2026-12-23 FIX: loop() fully non-blocking (Wi-Fi retry, buzzer, publish).
// 2026-12-29 ADD: 0.96" OLED SSD1306 (128x64, I2C SDA=26 SCL=27) 2x2 grid
//                 (Temp / Hum / Dist / IR) showing LIVE readings read
//                 directly from the physical sensors in loop() - NOT from
//                 MQTT/oneM2M/dashboard. Use it to compare with dashboard.
// ======================================================================
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#include "secrets.h"
#include "certs.h"

#define IR_PIN     4    // D4  - IR Obstacle Sensor (LOW = obstacle)
#define TRIG_PIN   5    // D5  - HC-SR04 TRIG
#define ECHO_PIN   17   // TX2 - HC-SR04 ECHO
#define DHT_PIN    14   // D14 - DHT11 data

#define LED_GREEN  18   // D18 - Secure State
#define LED_RED    19   // D19 - Attacker / Rogue Alert
#define LED_YELLOW 23   // D23 - Anomaly Warning / Init
#define BUZZER     21   // D21 - Active Buzzer
#define BUTTON     13   // D13 - Manual Rogue Emulation Button

// 0.96" OLED SSD1306 (128x64, I2C). GPIO 21 is taken by the buzzer, so I2C
// is remapped here (ESP32 allows I2C on almost any free GPIO pair).
#define OLED_SDA      26
#define OLED_SCL      27
#define SCREEN_WIDTH  128
#define SCREEN_HEIGHT 64
#define OLED_ADDR     0x3C
#define OLED_REFRESH_MS 500

const unsigned long SENSOR_INTERVAL_MS  = 1000;
const unsigned long DHT_INTERVAL_MS     = 2000;
const unsigned long PUBLISH_INTERVAL_MS = 1000;
const unsigned long WIFI_RETRY_MS       = 15000;
const unsigned long MQTT_RETRY_MS       = 5000;
const unsigned long BUTTON_DEBOUNCE_MS  = 150;

bool isManualRogueMode = false;

// Button press latch (interrupt driven, active LOW, INPUT_PULLUP)
volatile bool buttonPressPending = false;
volatile unsigned long lastButtonIsrMs = 0;

void IRAM_ATTR onButtonPress() {
  unsigned long now = millis();
  if (now - lastButtonIsrMs > BUTTON_DEBOUNCE_MS) {
    lastButtonIsrMs = now;
    buttonPressPending = true;
  }
}

WiFiClientSecure tlsClient;
PubSubClient mqtt(tlsClient);
DHT dht(DHT_PIN, DHT11);
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

// LIVE physical sensor readings (read directly on the ESP32 every loop).
// The OLED shows THESE values, not anything received back from the network.
float lastTemp = NAN;
float lastHum  = NAN;
float lastDistance = 999.0;
bool  lastIrBlocked = false;

unsigned long lastSensorMs = 0;
unsigned long lastPublishMs = 0;
unsigned long lastMqttTryMs = 0;
unsigned long lastDhtMs = 0;
unsigned long lastWifiTryMs = 0;
unsigned long lastOledMs = 0;
bool wifiWasConnected = false;
bool oledOk = false;

float readDistanceCM() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  long duration = pulseIn(ECHO_PIN, HIGH, 30000); // 30ms timeout (blocking, max 30 ms/s)
  if (duration == 0) return 999.0;
  return duration * 0.0343 / 2.0;
}

// One-shot (brief) Wi-Fi attempt. NEVER wait in a loop here.
void beginWiFiAttempt() {
  Serial.print("[WIFI] Attempting: ");
  Serial.println(WIFI_SSID);
  WiFi.disconnect();      // cancel any half-finished attempt cleanly
  delay(50);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
}

bool connectMQTT() {
  if (WiFi.status() != WL_CONNECTED) return false;
  tlsClient.setCACert(CA_CERT);
  tlsClient.setCertificate(CLIENT_CERT);
  tlsClient.setPrivateKey(CLIENT_KEY);
  tlsClient.setTimeout(3);        // seconds - keep TLS I/O from hanging the loop
  String clientId = String("esp32-") + DEVICE_ID;
  Serial.print("[MQTT] Connecting to ");
  Serial.print(MQTT_HOST);
  Serial.print(":");
  Serial.println(MQTT_PORT);
  if (mqtt.connect(clientId.c_str())) {
    Serial.println("[MQTT] CONNECTED (mTLS verified)");
    return true;
  }
  Serial.print("[MQTT] FAILED rc=");
  Serial.print(mqtt.state());
  Serial.print(" epoch=");
  Serial.print((unsigned long)time(nullptr));
  char err[160] = {0};
  int ecode = tlsClient.lastError(err, sizeof(err));
  Serial.print(" tlsErr=");
  Serial.print(ecode);
  Serial.print(" ");
  Serial.println(err);
  return false;
}

void oledSplash(const char* msg) {
  if (!oledOk) return;
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println("ZeroTrustGuard");
  display.println("sensor01 node");
  display.println("");
  display.println(msg);
  display.display();
}

// ---- OLED 2x2 grid helpers (128x64, default 5x7 GFX font) ----
// Labels are drawn with 5-px advance (no gap) so "Temp Sensor" (11 chars =
// 55 px) fits inside a 62-px cell.
void drawTightText(int x, int y, const char* s) {
  for (const char* p = s; *p; ++p) {
    display.drawChar(x, y, *p, SSD1306_WHITE, SSD1306_BLACK, 1);
    x += 5;
  }
}

void drawCellLabel(int cx, int y, const char* s) {
  int w = (int)strlen(s) * 5;
  int x = cx - w / 2;
  drawTightText(x, y, s);
  display.drawFastHLine(x, y + 8, w, SSD1306_WHITE);   // underline
}

void drawCellValue(int cx, int cy, const char* s) {
  // size 2 if it fits inside the 62-px cell, otherwise size 1
  int w2 = (int)strlen(s) * 12 - 2;
  uint8_t sz = (w2 <= 60) ? 2 : 1;
  int w = (int)strlen(s) * 6 * sz - sz;
  int x = cx - w / 2;
  int y = cy - (7 * sz) / 2;
  display.setTextSize(sz);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(x, y);
  display.print(s);
  display.setTextSize(1);
}

// Draw the 2x2 live sensor grid (Temp | Hum / Dist | IR).
// Values come straight from the local sensor variables - never from MQTT.
void drawOled() {
  if (!oledOk) return;
  char v[16];

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);
  display.setTextSize(1);

  // Frame + dividers (matches the 2x2 reference layout)
  display.drawRect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, SSD1306_WHITE);
  display.drawFastVLine(64, 1, SCREEN_HEIGHT - 2, SSD1306_WHITE);
  display.drawFastHLine(1, 32, SCREEN_WIDTH - 2, SSD1306_WHITE);

  // Top-left: temperature (live DHT11)
  drawCellLabel(32, 3, "Temp Sensor");
  if (isnan(lastTemp)) strcpy(v, "n/a");
  else snprintf(v, sizeof(v), "%.1fC", lastTemp);
  drawCellValue(32, 22, v);

  // Top-right: humidity (live DHT11)
  drawCellLabel(96, 3, "Hum Sensor");
  if (isnan(lastHum)) strcpy(v, "n/a");
  else snprintf(v, sizeof(v), "%.1f%%", lastHum);
  drawCellValue(96, 22, v);

  // Bottom-left: distance (live HC-SR04)
  drawCellLabel(32, 35, "Dist Sensor");
  snprintf(v, sizeof(v), "%.0fcm", lastDistance);
  drawCellValue(32, 54, v);

  // Bottom-right: IR obstacle (live digital IR sensor)
  drawCellLabel(96, 35, "IR Sensor");
  drawCellValue(96, 54, lastIrBlocked ? "Obstacle" : "Clear");

  display.display();
}

void setup() {
  Serial.begin(115200);

  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_RED, OUTPUT);
  pinMode(LED_YELLOW, OUTPUT);
  pinMode(BUZZER, OUTPUT);
  pinMode(BUTTON, INPUT_PULLUP);
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(IR_PIN, INPUT);

  digitalWrite(LED_YELLOW, HIGH);
  Serial.println("==============================================");
  Serial.println(" [SYSTEM BOOT] ZeroTrustGuard Node sensor01");
  Serial.println("==============================================");
  Serial.print("[BTN] idle level = ");
  Serial.println(digitalRead(BUTTON) == HIGH ? "HIGH (OK - pullup, button to GND)" : "LOW (WARNING - pin is being held LOW / wired to GND?)");
  attachInterrupt(digitalPinToInterrupt(BUTTON), onButtonPress, FALLING);

  dht.begin();

  // OLED init (I2C remapped to 26/27 because 21 is the buzzer)
  Wire.begin(OLED_SDA, OLED_SCL);
  Wire.setClock(400000);
  oledOk = display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
  if (!oledOk) oledOk = display.begin(SSD1306_SWITCHCAPVCC, 0x3D);
  if (oledOk) {
    Serial.println("[OLED] SSD1306 128x64 ready (SDA=26 SCL=27)");
    oledSplash("Booting...");
  } else {
    Serial.println("[OLED] NOT FOUND - check VCC=3V3 GND SDA=26 SCL=27 addr 0x3C/0x3D");
  }

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);        // disable modem sleep -> removes multi-second latency spikes
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("[WIFI] Connecting to ");
  Serial.println(WIFI_SSID);
  oledSplash("WiFi connecting...");
  unsigned long t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 20000) {
    delay(250);
    Serial.print(".");
  }
  if (WiFi.status() == WL_CONNECTED) {
    wifiWasConnected = true;
    Serial.print("\n[WIFI] Connected, IP=");
    Serial.println(WiFi.localIP());
    configTime(8 * 3600, 0, "pool.ntp.org", "time.google.com"); // +8 local time for OLED; epoch still UTC
    Serial.print("[NTP] Syncing time");
    unsigned long ntpT0 = millis();
    while (time(nullptr) < 1700000000UL && millis() - ntpT0 < 15000) {
      delay(250);
      Serial.print(".");
    }
    Serial.print(" epoch=");
    Serial.println((unsigned long)time(nullptr));
  } else {
    Serial.println("\n[WIFI] Not connected at boot - loop will retry in background");
  }

  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setKeepAlive(30);
  mqtt.setBufferSize(512);
  mqtt.setSocketTimeout(3);

  delay(1500);
  digitalWrite(LED_YELLOW, LOW);
  drawOled();
}

void loop() {
  // 1. Button (latched by interrupt -> press is never missed even if loop stalls)
  if (buttonPressPending) {
    buttonPressPending = false;
    isManualRogueMode = !isManualRogueMode;
    Serial.print("[TAMPER] Manual rogue mode = ");
    Serial.println(isManualRogueMode ? "ON" : "OFF");
  }

  // 2. Sensor reads (every 1s; HC-SR04 pulseIn max 30 ms, DHT11 every 2s)
  if (millis() - lastSensorMs >= SENSOR_INTERVAL_MS) {
    lastSensorMs = millis();
    lastDistance = readDistanceCM();
    lastIrBlocked = (digitalRead(IR_PIN) == LOW);

    if (millis() - lastDhtMs >= DHT_INTERVAL_MS) {
      lastDhtMs = millis();
      float t = dht.readTemperature();
      float h = dht.readHumidity();
      if (!isnan(t)) lastTemp = t;
      if (!isnan(h)) lastHum = h;
    }
  }

  float distance = lastDistance;
  bool irBlocked = lastIrBlocked;
  bool isAutomaticAttack = (irBlocked && distance < 3.0);
  bool isAnomaly = (irBlocked || distance < 6.0);
  bool tamper = (isManualRogueMode || isAutomaticAttack);

  const char* stateStr = "secure";
  if (tamper) stateStr = "rogue";
  else if (isAnomaly) stateStr = "warning";

  // 3. Local indicators (non-blocking; buzzer = 100 ms beep every 500 ms)
  if (tamper) {
    digitalWrite(LED_GREEN, LOW);
    digitalWrite(LED_YELLOW, LOW);
    digitalWrite(LED_RED, HIGH);
    digitalWrite(BUZZER, ((millis() / 100) % 5 == 0) ? HIGH : LOW);
  } else if (isAnomaly) {
    digitalWrite(LED_GREEN, LOW);
    digitalWrite(LED_YELLOW, HIGH);
    digitalWrite(LED_RED, LOW);
    digitalWrite(BUZZER, LOW);
  } else {
    digitalWrite(LED_GREEN, HIGH);
    digitalWrite(LED_YELLOW, LOW);
    digitalWrite(LED_RED, LOW);
    digitalWrite(BUZZER, LOW);
  }

  // 4. Wi-Fi maintenance (non-blocking)
  if (WiFi.status() == WL_CONNECTED) {
    if (!wifiWasConnected) {
      wifiWasConnected = true;
      Serial.print("[WIFI] Connected, IP=");
      Serial.println(WiFi.localIP());
    }
  } else {
    if (wifiWasConnected) {
      wifiWasConnected = false;
      Serial.println("[WIFI] Connection lost");
    }
    if (millis() - lastWifiTryMs >= WIFI_RETRY_MS) {
      lastWifiTryMs = millis();
      beginWiFiAttempt();
    }
  }

  // 5. MQTT maintenance (only when Wi-Fi is up; never while WiFi.begin is pending)
  if (WiFi.status() == WL_CONNECTED) {
    if (!mqtt.connected() && millis() - lastMqttTryMs >= MQTT_RETRY_MS) {
      lastMqttTryMs = millis();
      connectMQTT();
    }
    if (mqtt.connected()) mqtt.loop();
  }

  // 6. Publish telemetry (every 1s). Schedule is set AFTER publish so a slow
  //    publish never causes a catch-up burst of back-to-back messages.
  if (millis() - lastPublishMs >= PUBLISH_INTERVAL_MS) {
    char payload[300];
    if (!isnan(lastTemp)) {
      snprintf(payload, sizeof(payload),
               "{\"device\":\"%s\",\"temp_c\":%.1f,\"humidity\":%.1f,\"distance_cm\":%.1f,"
               "\"ir\":%d,\"tamper\":%s,\"state\":\"%s\",\"ts\":%lu}",
               DEVICE_ID, lastTemp, isnan(lastHum) ? 0.0 : lastHum, distance,
               irBlocked ? 1 : 0, tamper ? "true" : "false", stateStr,
               (unsigned long)(time(nullptr)));
    } else {
      snprintf(payload, sizeof(payload),
               "{\"device\":\"%s\",\"distance_cm\":%.1f,"
               "\"ir\":%d,\"tamper\":%s,\"state\":\"%s\",\"ts\":%lu}",
               DEVICE_ID, distance, irBlocked ? 1 : 0, tamper ? "true" : "false",
               stateStr, (unsigned long)(time(nullptr)));
    }

    if (mqtt.connected()) {
      bool ok = mqtt.publish(MQTT_TOPIC, payload);
      Serial.print(ok ? "[PUB OK] " : "[PUB FAIL] ");
      Serial.print(stateStr);
      Serial.print(" dist=");
      Serial.print(distance, 1);
      Serial.print(" ir=");
      Serial.print(irBlocked ? "BLOCKED" : "CLEAR");
      Serial.print(" temp=");
      Serial.println(isnan(lastTemp) ? "n/a" : String(lastTemp, 1));
    } else {
      Serial.println("[MQTT] offline - telemetry not sent");
    }
    lastPublishMs = millis();  // set AFTER publish
  }

  // 7. OLED refresh (500 ms; full buffer I2C write at 400 kHz ~12 ms)
  if (oledOk && millis() - lastOledMs >= OLED_REFRESH_MS) {
    lastOledMs = millis();
    drawOled();
  }
}
