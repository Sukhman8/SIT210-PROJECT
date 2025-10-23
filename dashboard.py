from flask import Flask, render_template_string
import sqlite3
import pandas as pd
import plotly.express as px

app = Flask(__name__)

# -------------------- HTML TEMPLATE --------------------
TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Cold Storage Dashboard</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        body { font-family: Arial, sans-serif; margin: 30px; background-color: #f4f4f4; }
        h1 { text-align: center; color: #333; }
        .banner {
            color: white; font-weight: bold; text-align: center;
            padding: 15px; border-radius: 5px; margin-bottom: 20px;
        }
        .alert-banner { background-color: red; animation: blink 1s infinite; }
        .normal-banner { background-color: green; }
        @keyframes blink { 50% { opacity: 0.5; } }

        .summary {
            display: flex; justify-content: center; gap: 30px; margin-bottom: 30px;
        }
        .card {
            background-color: white; border-radius: 8px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
            padding: 15px 30px; text-align: center;
            font-weight: bold; font-size: 18px; color: #333;
        }
        .chart { margin-bottom: 40px; }
    </style>
    <script>
        // Auto-refresh every 4 seconds
        setInterval(() => { location.reload(); }, 4000);
    </script>
</head>
<body>
    <h1>Cold Storage Monitoring Dashboard</h1>
    <div class="banner {% if alert %}alert-banner{% else %}normal-banner{% endif %}">
        {% if alert %}
            ALERT: {{ alert_message }}
        {% else %}
            SYSTEM NORMAL: All readings stable.
        {% endif %}
    </div>

    <div class="summary">
        <div class="card">Latest Temp: {{ latest_temp }}Â°C</div>
        <div class="card">Latest Humidity: {{ latest_hum }}%</div>
        <div class="card">Latest Vibration: {{ latest_vib }}</div>
    </div>

    <div id="temp_chart" class="chart"></div>
    <div id="hum_chart" class="chart"></div>
    <div id="vib_chart" class="chart"></div>

    <script>
        var temp_chart = {{ temp_chart | safe }};
        var hum_chart = {{ hum_chart | safe }};
        var vib_chart = {{ vib_chart | safe }};
        Plotly.newPlot('temp_chart', temp_chart.data, temp_chart.layout);
        Plotly.newPlot('hum_chart', hum_chart.data, hum_chart.layout);
        Plotly.newPlot('vib_chart', vib_chart.data, vib_chart.layout);
    </script>
</body>
</html>
"""

# -------------------- FLASK ROUTE --------------------
@app.route("/")
def home():
    conn = sqlite3.connect("coldstorage.db", check_same_thread=False)
    df = pd.read_sql_query("SELECT * FROM sensor_data ORDER BY id DESC LIMIT 30", conn)
    conn.close()

    df = df.sort_values(by="id", ascending=True).reset_index(drop=True)

    if df.empty:
        return "No data yet. Run mqtt_subscriber.py first."

    fig_temp = px.line(df, x="timestamp", y="temperature", title="Temperature (Â°C)")
    fig_hum = px.line(df, x="timestamp", y="humidity", title="Humidity (%)")
    fig_vib = px.line(df, x="timestamp", y="vibration", title="Vibration Level")

    latest_temp = round(df["temperature"].iloc[-1], 2)
    latest_hum = round(df["humidity"].iloc[-1], 2)
    latest_vib = round(df["vibration"].iloc[-1], 2)

    alert = False
    alert_message = ""
    if latest_temp > 30:
        alert = True
        alert_message = f"High Temperature Detected: {latest_temp}Â°C"
    elif latest_vib > 2:
        alert = True
        alert_message = f"Abnormal Vibration Detected: {latest_vib}"

    return render_template_string(
        TEMPLATE,
        temp_chart=fig_temp.to_json(),
        hum_chart=fig_hum.to_json(),
        vib_chart=fig_vib.to_json(),
        alert=alert,
        alert_message=alert_message,
        latest_temp=latest_temp,
        latest_hum=latest_hum,
        latest_vib=latest_vib,
    )

# -------------------- RUN APP --------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
