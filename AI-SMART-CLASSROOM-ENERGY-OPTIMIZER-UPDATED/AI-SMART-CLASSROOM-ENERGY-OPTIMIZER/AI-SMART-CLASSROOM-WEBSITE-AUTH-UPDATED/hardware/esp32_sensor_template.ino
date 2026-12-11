/*
  ESP32 telemetry starter for PIR + DHT11 + LDR + INA219.
  Install libraries: DHT sensor library, Adafruit INA219.
  Update Wi-Fi, server URL, classroom ID and optional device token.
  CAUTION: do not connect mains AC to ESP32/INA219/breadboard.
*/
#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <Adafruit_INA219.h>
#include "DHT.h"
#define PIR_PIN 27
#define LDR_PIN 34
#define DHT_PIN 4
#define DHT_TYPE DHT11
#define LIGHT_RELAY 25
#define FAN_RELAY 26
const char* WIFI_NAME="YOUR_WIFI";
const char* WIFI_PASSWORD="YOUR_PASSWORD";
const char* API_URL="http://YOUR_COMPUTER_IP:5000/api/telemetry";
const char* DEVICE_TOKEN=""; // Set same DEVICE_API_TOKEN on server if enabled
const int CLASSROOM_ID=1;
DHT dht(DHT_PIN,DHT_TYPE); Adafruit_INA219 ina219;
unsigned long lastSend=0;
void setup(){
 Serial.begin(115200); pinMode(PIR_PIN,INPUT); pinMode(LDR_PIN,INPUT);
 pinMode(LIGHT_RELAY,OUTPUT); pinMode(FAN_RELAY,OUTPUT);
 digitalWrite(LIGHT_RELAY,LOW); digitalWrite(FAN_RELAY,LOW);
 dht.begin(); Wire.begin(); ina219.begin();
 WiFi.begin(WIFI_NAME,WIFI_PASSWORD);
 while(WiFi.status()!=WL_CONNECTED){delay(500);Serial.print(".");}
 Serial.println("\nWiFi connected");
}
void loop(){
 if(millis()-lastSend<5000)return; lastSend=millis();
 float t=dht.readTemperature(), h=dht.readHumidity();
 if(isnan(t)||isnan(h)){Serial.println("DHT read failed");return;}
 int pir=digitalRead(PIR_PIN), ldr=analogRead(LDR_PIN);
 float v=ina219.getBusVoltage_V(), current=ina219.getCurrent_mA()/1000.0;
 float power=ina219.getPower_mW()/1000.0;
 // Demonstration policy only: tune thresholds after calibration and safety review.
 int lightState=(pir && ldr<1500)?1:0;
 int fanState=(pir && t>28.0)?1:0;
 digitalWrite(LIGHT_RELAY,lightState?HIGH:LOW);
 digitalWrite(FAN_RELAY,fanState?HIGH:LOW);
 if(WiFi.status()==WL_CONNECTED){
  HTTPClient http; http.begin(API_URL); http.addHeader("Content-Type","application/json");
  if(strlen(DEVICE_TOKEN)>0){http.addHeader("X-Device-Token",DEVICE_TOKEN);}
  String body="{\"classroom_id\":"+String(CLASSROOM_ID)+",\"pir\":"+String(pir)+
  ",\"temperature\":"+String(t,1)+",\"humidity\":"+String(h,1)+",\"ldr\":"+String(ldr)+
  ",\"voltage\":"+String(v,2)+",\"current\":"+String(current,3)+",\"power\":"+String(power,2)+
  ",\"energy\":0.0001,\"light_relay\":"+String(lightState)+",\"fan_relay\":"+String(fanState)+"}";
  int code=http.POST(body); Serial.printf("POST %d %s\n",code,body.c_str()); http.end();
 }
}
