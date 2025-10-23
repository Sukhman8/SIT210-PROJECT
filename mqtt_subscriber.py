import paho.mqtt.client as mqtt
import json, sqlite3, requests, time
from datetime import datetime

# Telegram credentials (replaced as requested)
BOT_TOKEN = "8474560390:AAEOqQOZzNxEzeFQou52yy-4DSfr_v33ZMA"
CHAT_ID = "7087106425"

# SQLite setup
conn = sqlite3.connect('coldstorage.db', check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS sensor_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT,
    temperature REAL,
    humidity REAL,
    vibration REAL
)''')
conn.commit()

# Telegram alert function
def send_telegram_alert(msg):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        r = requests.post(url, data={"chat_id": CHAT_ID, "text": msg})
        if r.status_code == 200:
            print("Telegram alert sent.")
        else:
            print("Telegram failed:", r.text)
    except Exception as e:
        print("Telegram error:", e)

# MQTT callbacks
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to MQTT broker.")
        client.subscribe("coldstorage/data")
    else:
        print("Connection failed, code:", rc)

def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())
        temp = float(data.get("temperature", 0))
        hum  = float(data.get("humidity", 0))
        vib  = float(data.get("vibration", 0))
        ts   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Store data in DB
        c.execute("INSERT INTO sensor_data(timestamp, temperature, humidity, vibration) VALUES (?, ?, ?, ?)",
                  (ts, temp, hum, vib))
        conn.commit()
        time.sleep(0.3)

        print(f"{ts} | Temp: {temp}Â°C  Humidity: {hum}%  Vibration: {vib}")

        # Alert conditions
        if temp > 30:
            send_telegram_alert(f"High Temperature Detected: {temp}Â°C at {ts}")
        elif vib > 2:
            send_telegram_alert(f"Abnormal Vibration Detected: {vib} at {ts}")

    except Exception as e:
        print("Message error:", e)

# Setup MQTT client
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

# Connect to broker and start listening
print("Connecting to MQTT broker...")
client.connect("localhost", 1883, 60)
print("Listening for data...")
client.loop_forever()

