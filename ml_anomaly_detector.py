import sqlite3
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from datetime import datetime
import time
import requests

# ---- Telegram details ----
BOT_TOKEN = "8474560390:AAEOqQOZzNxEzeFQou52yy-4DSfr_v33ZMA"
CHAT_ID = "7087106425"

# ---- Function to send alerts ----
def send_telegram_alert(msg):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        r = requests.post(url, data={"chat_id": CHAT_ID, "text": msg})
        if r.status_code == 200:
            print("Telegram alert sent:", msg)
        else:
            print("Telegram failed:", r.text)
    except Exception as e:
        print("Telegram error:", e)

# ---- Train Model on Historical Data ----
def train_model():
    conn = sqlite3.connect("coldstorage.db")
    df = pd.read_sql_query("SELECT temperature, humidity, vibration FROM sensor_data", conn)
    conn.close()

    if len(df) < 20:
        print("Not enough data to train the model.")
        return None

    model = IsolationForest(contamination=0.1, random_state=42)
    model.fit(df)
    print("Model trained successfully on", len(df), "records.")
    return model

# ---- Monitor new data ----
def monitor_data(model):
    conn = sqlite3.connect("coldstorage.db", check_same_thread=False)
    last_id = 0

    while True:
        df = pd.read_sql_query("SELECT * FROM sensor_data ORDER BY id DESC LIMIT 1", conn)
        if not df.empty:
            new_id = df["id"].iloc[-1]
            if new_id != last_id:
                last_id = new_id
                temp = df["temperature"].iloc[-1]
                hum = df["humidity"].iloc[-1]
                vib = df["vibration"].iloc[-1]
                ts = df["timestamp"].iloc[-1]

                sample = np.array([[temp, hum, vib]])
                prediction = model.predict(pd.DataFrame(sample, columns=["temperature", "humidity", "vibration"]))[0]

                if prediction == -1:
                    msg = f"ML Anomaly Detected at {ts}\nTemp: {temp}Â°C, Humidity: {hum}%, Vibration: {vib}"
                    print(msg)
                    send_telegram_alert(msg)
                else:
                    print(f"{ts} - Normal Reading: T={temp}Â°C, H={hum}%, V={vib}")

        # --- Log ML result into database (creates column if missing) ---
        try:
            conn.execute("ALTER TABLE sensor_data ADD COLUMN ml_result TEXT")
        except:
            pass  # column already exists

        conn.execute("UPDATE sensor_data SET ml_result=? WHERE id=?",
                     ("Anomaly" if prediction == -1 else "Normal", last_id))
        conn.commit()

        time.sleep(3)

# ---- Main ----
if __name__ == "__main__":
    model = train_model()
    if model:
        monitor_data(model)
