# 設定檔範例：複製一份並改名為 wifi_config.py，再填入真實的值
# wifi_config.py 已列入 .gitignore，不會被上傳到 GitHub

WIFI_SSID = "your-wifi-name"
WIFI_PASSWORD = "your-wifi-password"

MQTT_BROKER = "test.mosquitto.org"
MQTT_PORT = 1883
MQTT_USER = None        # 公共 broker 不需要帳密；課堂 broker 再填入
MQTT_PASSWORD = None

# 所有 topic 的共同前綴
TOPIC_BASE = "course/115-1/D1585008/closet"
