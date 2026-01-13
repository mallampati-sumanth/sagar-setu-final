#include <ESP8266WiFi.h>
#include <ESP8266HTTPClient.h>

// LED & buzzer pins
const int RED_LED = D2;     
const int GREEN_LED = D3;   
const int YELLOW_LED = D4;  
const int BUZZER = D5;      

// WiFi credentials - CHANGE THESE TO YOUR NETWORK
const char* ssid = "sumanth";
const char* password = "123123123";

// Django server URL - CHANGE THIS TO YOUR SERVER IP/DOMAIN
// For local testing: Use your computer's IP address (not 127.0.0.1)
// For production: "http://your-domain.com/api/hardware/remote/"
const char* serverUrl = "http://192.168.137.1:8001/api/hardware/remote/";

String selectedHazard = "";
String deviceID = "IR_REMOTE_001";  // Change this for each device

void setup() {
  Serial.begin(115200);
  delay(200);

  // Set pins as OUTPUT
  pinMode(RED_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(YELLOW_LED, OUTPUT);
  pinMode(BUZZER, OUTPUT);

  Serial.println("\n========================================");
  Serial.println("SagarSetu Hardware Alert Device");
  Serial.println("For people WITHOUT mobile phones");
  Serial.println("========================================\n");
  Serial.println("Device Ready. Type 1-6 to select hazard. Type 's' to SEND.");
  Serial.println("1 = Cyclone");
  Serial.println("2 = Tsunami");
  Serial.println("3 = Storm");
  Serial.println("4 = Flood");
  Serial.println("5 = Pollution");
  Serial.println("6 = Accident");
  Serial.println("s = SEND ALERT\n");

  // Connect to WiFi
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(300);
    Serial.print(".");
  }
  Serial.println("\n✓ WiFi Connected!");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());
  Serial.println("Device is ONLINE and ready to send alerts!\n");
}

void loop() {
  if (Serial.available()) {
    char key = Serial.read();

    switch (key) {
      case '1': 
        selectedHazard = "cyclone"; 
        showPattern(true, false, false); 
        Serial.println("🌀 Cyclone selected"); 
        break;
        
      case '2': 
        selectedHazard = "tsunami"; 
        showPattern(false, false, true); 
        Serial.println("🌊 Tsunami selected"); 
        break;
        
      case '3': 
        selectedHazard = "storm"; 
        showPattern(false, true, false); 
        Serial.println("🌪️ Storm selected"); 
        break;
        
      case '4': 
        selectedHazard = "flood"; 
        showPattern(true, true, false); 
        Serial.println("💧 Flood selected"); 
        break;
        
      case '5': 
        selectedHazard = "pollution"; 
        showPattern(true, false, true); 
        Serial.println("☣️ Pollution selected"); 
        break;
        
      case '6': 
        selectedHazard = "accident"; 
        showPattern(false, true, true); 
        Serial.println("🚢 Accident selected"); 
        break;
        
      case 's':
      case 'S':
        if (selectedHazard != "") {
          Serial.println("\n📡 Sending alert to admin panel...");
          sendAlert();
          confirmationFeedback();
          selectedHazard = "";
        } else {
          Serial.println("⚠️ Please select a hazard first (1-6)");
        }
        break;
    }
  }
}

// Show LED combination + buzzer beep
void showPattern(bool red, bool green, bool yellow) {
  digitalWrite(RED_LED, red ? HIGH : LOW);
  digitalWrite(GREEN_LED, green ? HIGH : LOW);
  digitalWrite(YELLOW_LED, yellow ? HIGH : LOW);
  
  // Use digitalWrite for buzzer to avoid memory issues
  digitalWrite(BUZZER, HIGH);
  delay(200);
  digitalWrite(BUZZER, LOW);
  
  delay(100);
  digitalWrite(RED_LED, LOW);
  digitalWrite(GREEN_LED, LOW);
  digitalWrite(YELLOW_LED, LOW);
}

// Confirmation feedback: flash all LEDs + buzzer
void confirmationFeedback() {
  Serial.println("✅ Alert sent successfully!");
  Serial.println("Admin will verify and approve the report.\n");
  
  for (int i = 0; i < 3; i++) {
    digitalWrite(RED_LED, HIGH);
    digitalWrite(GREEN_LED, HIGH);
    digitalWrite(YELLOW_LED, HIGH);
    
    // Use digitalWrite instead of tone to avoid crash
    digitalWrite(BUZZER, HIGH);
    delay(150);
    digitalWrite(BUZZER, LOW);
    
    delay(50);
    digitalWrite(RED_LED, LOW);
    digitalWrite(GREEN_LED, LOW);
    digitalWrite(YELLOW_LED, LOW);
    delay(200);
  }
  
  // Free up memory
  delay(100);
}

// Send alert via HTTP POST to Django server
void sendAlert() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("❌ WiFi Error! Not connected.");
    return;
  }

  HTTPClient http;
  WiFiClient client;

  http.begin(client, serverUrl);
  http.addHeader("Content-Type", "application/json");

  // Create JSON payload with device info
  String payload = "{\"device_id\":\"" + deviceID +
                   "\",\"hazard_type\":\"" + selectedHazard +
                   "\",\"latitude\":16.5062," +
                   "\"longitude\":80.6480," +
                   "\"led_confirmed\":true," +
                   "\"buzzer_confirmed\":true}";

  Serial.println("Payload: " + payload);
  
  int responseCode = http.POST(payload);
  
  if (responseCode > 0) {
    Serial.print("✓ Server Response Code: ");
    Serial.println(responseCode);
    
    String response = http.getString();
    Serial.println("Response: " + response);
    
    if (responseCode == 201) {
      Serial.println("🎉 SUCCESS! Alert received by admin panel.");
    }
  } else {
    Serial.print("❌ Error sending alert. Code: ");
    Serial.println(responseCode);
  }

  http.end();
}
