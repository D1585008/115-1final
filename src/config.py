"""電腦端設定：broker、topic、預設門檻、資料檔位置。"""
from pathlib import Path

MQTT_BROKER = "test.mosquitto.org"
MQTT_PORT = 1883

TOPIC_BASE = "course/115-1/D1585008/closet"
TOPIC_DHT = f"{TOPIC_BASE}/dht"        # ESP32 → 電腦：溫濕度
TOPIC_CMD = f"{TOPIC_BASE}/cmd"        # 電腦／Dashboard → ESP32：alarm_on / alarm_off
TOPIC_ALERT = f"{TOPIC_BASE}/alert"    # 電腦 → Dashboard：警報狀態
TOPIC_STATUS = f"{TOPIC_BASE}/status"  # ESP32 上線／離線（LWT）

DEFAULT_TEMP_LIMIT = 30.0   # °C
DEFAULT_HUMI_LIMIT = 75.0   # %

# 專案根目錄/data/readings.csv
DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "readings.csv"
