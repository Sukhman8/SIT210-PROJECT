#include <WiFiNINA.h>
#include <ArduinoMqttClient.h>
#include <DHT.h>
#include <DHT_U.h>
#include <Arduino_LSM6DS3.h>

#define DHTPIN 2         // DHT data pin connected to D2
#define DHTTYPE DHT22    // Change to DHT11 if using that
DHT dht(DHTPIN, DHTTYPE);

char ssid[] = "Makkar's S23";
char pass[] = "makkar@123";
const char broker[] = "192.168.14.254";
int port = 1883;
const char topic[] = "coldstorage/data";

WiFiClient wifiClient;
MqttClient mqttClient(wifiClient);
unsigned long lastMillis = 0;

void setup() {
  Serial.begin(9600);
  if (!IMU.begin()) {
    Serial.println("Failed to init IMU!");
    while (1);
  }

  dht.begin();

  Serial.print("Connecting WiFi...");
  while (WiFi.begin(ssid, pass) != WL_CONNECTED) {
    delay(2000);
    Serial.print(".");
  }
  Serial.println("\nWiFi connected!");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());

  if (!mqttClient.connect(broker, port)) {
    Serial.print("MQTT failed! Code=");
    Serial.println(mqttClient.connectError());
    while (1);
  }
  Serial.println("MQTT connected!");
}

void loop() {
  mqttClient.poll();

  if (millis() - lastMillis > 3000) {
    lastMillis = millis();

    float t = dht.readTemperature();
    float h = dht.readHumidity();

    if (isnan(t) || isnan(h)) {
      Serial.println("Failed to read from DHT sensor!");
      return;
    }

    float x, y, z;
    IMU.readAcceleration(x, y, z);
    float vib = sqrt(x * x + y * y + z * z);

    String payload = "{";
    payload += "\"temperature\":" + String(t, 2) + ",";
    payload += "\"humidity\":" + String(h, 2) + ",";
    payload += "\"vibration\":" + String(vib, 4);
    payload += "}";

    Serial.println(payload);

    mqttClient.beginMessage(topic);
    mqttClient.print(payload);
    mqttClient.endMessage();
  }
}
