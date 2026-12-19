"""衣櫃防霉監測節點（ESP32 / MicroPython）

功能：
- 每 5 秒讀取 DHT11 溫濕度，publish 到 <TOPIC_BASE>/dht
- subscribe <TOPIC_BASE>/cmd，收到 alarm_on / alarm_off 控制 RGB LED 與蜂鳴器
- RGB LED 燈號：藍 = 連線中、綠 = 正常、紅 = 警報
- 連線時用 LWT（遺囑訊息）設定 <TOPIC_BASE>/status，斷線時 broker 自動發布 offline
- WiFi 斷線、broker 連不上、感測器讀取失敗時都不會讓程式當掉
"""
import time
import json
import machine
import ubinascii
import network
import dht
from machine import Pin, PWM
from umqtt.simple import MQTTClient

import wifi_config as cfg

# ---- 硬體腳位 ----
DHT_PIN = 4          # DHT11 DATA
BUZZER_PIN = 25      # MH-FMD 無源蜂鳴器 I/O（低電位觸發）
RED_PIN = 23         # RGB LED 紅（串電阻）
GREEN_PIN = 22       # RGB LED 綠（串電阻）
BLUE_PIN = 21        # RGB LED 藍（串電阻）
COMMON_ANODE = False # 共陽極 RGB LED 改成 True（最長腳接 3V3 的那種）

BUZZER_FREQ = 2000       # 無源蜂鳴器靠 PWM 頻率發聲（Hz）
BUZZER_SOUND = 32768     # duty 50%：發出聲音
BUZZER_SILENT = 65535    # duty 100%（一直高電位）：低電位觸發的模組不會響

PUBLISH_INTERVAL_MS = 5000   # 上報間隔
RECONNECT_DELAY_S = 5        # 斷線後等待幾秒再重連

# ---- MQTT topics ----
TOPIC_DHT = (cfg.TOPIC_BASE + "/dht").encode()
TOPIC_CMD = (cfg.TOPIC_BASE + "/cmd").encode()
TOPIC_STATUS = (cfg.TOPIC_BASE + "/status").encode()

sensor = dht.DHT11(Pin(DHT_PIN))
buzzer = PWM(Pin(BUZZER_PIN))
buzzer.freq(BUZZER_FREQ)
buzzer.duty_u16(BUZZER_SILENT)
rgb_pins = (Pin(RED_PIN, Pin.OUT), Pin(GREEN_PIN, Pin.OUT), Pin(BLUE_PIN, Pin.OUT))
wlan = network.WLAN(network.STA_IF)

alarm_active = False   # 目前是否處於警報狀態
buzzer_on = False      # 蜂鳴器此刻是否在響（警報時間歇切換）


def set_color(red, green, blue):
    """設定 RGB LED 顏色，每個參數是 0 或 1。"""
    for pin, value in zip(rgb_pins, (red, green, blue)):
        pin.value(1 - value if COMMON_ANODE else value)


def set_buzzer(on):
    """讓蜂鳴器發聲或安靜，回傳設定後的狀態。"""
    buzzer.duty_u16(BUZZER_SOUND if on else BUZZER_SILENT)
    return on


def set_alarm(state):
    """開啟或關閉警報：紅燈＋蜂鳴器間歇響，或綠燈＋安靜。"""
    global alarm_active, buzzer_on
    alarm_active = state
    if state:
        set_color(1, 0, 0)
    else:
        set_color(0, 1, 0)
        buzzer_on = set_buzzer(False)


def on_message(topic, msg):
    """收到 cmd topic 的指令時被呼叫。"""
    command = msg.decode().strip()
    print("收到指令:", command)
    if command == "alarm_on":
        set_alarm(True)
    elif command == "alarm_off":
        set_alarm(False)
    else:
        print("未知指令，忽略")


def connect_wifi(timeout_s=20):
    """連上 WiFi，成功回傳 True，逾時回傳 False。"""
    if wlan.isconnected():
        return True
    wlan.active(True)
    wlan.connect(cfg.WIFI_SSID, cfg.WIFI_PASSWORD)
    print("連線 WiFi", cfg.WIFI_SSID, end="")
    for _ in range(timeout_s):
        if wlan.isconnected():
            print("\nWiFi 已連線:", wlan.ifconfig()[0])
            return True
        print(".", end="")
        time.sleep(1)
    print("\nWiFi 連線逾時")
    return False


def connect_mqtt():
    """建立 MQTT 連線、設定 LWT、訂閱指令 topic，回傳 client。"""
    client_id = ubinascii.hexlify(machine.unique_id())
    client = MQTTClient(client_id, cfg.MQTT_BROKER, port=cfg.MQTT_PORT,
                        user=cfg.MQTT_USER, password=cfg.MQTT_PASSWORD,
                        keepalive=30)
    # 遺囑：ESP32 異常斷線時，broker 會替它發布 offline
    client.set_last_will(TOPIC_STATUS, b"offline", retain=True, qos=1)
    client.set_callback(on_message)
    client.connect()
    client.subscribe(TOPIC_CMD, qos=1)
    client.publish(TOPIC_STATUS, b"online", retain=True, qos=1)
    print("MQTT 已連線:", cfg.MQTT_BROKER)
    return client


def read_sensor():
    """讀取 DHT11，成功回傳 dict，失敗回傳 None（不讓例外往外丟）。"""
    try:
        sensor.measure()
        return {"temperature": sensor.temperature(),
                "humidity": sensor.humidity()}
    except OSError as e:
        print("DHT11 讀取失敗:", e)
        return None


def safe_disconnect(client):
    """盡量關閉舊連線，失敗也沒關係。"""
    try:
        client.disconnect()
    except Exception:
        pass


def main():
    global buzzer_on
    set_color(0, 0, 1)         # 藍燈：開機、連線中
    time.sleep(2)              # DHT11 通電後需要時間穩定
    client = None
    last_publish = time.ticks_ms()

    while True:
        try:
            if not connect_wifi():
                time.sleep(RECONNECT_DELAY_S)
                continue
            if client is None:
                client = connect_mqtt()
                if not alarm_active:
                    set_color(0, 1, 0)   # 綠燈：連線成功、狀態正常

            client.check_msg()   # 處理收到的指令（非阻塞）

            now = time.ticks_ms()
            if time.ticks_diff(now, last_publish) >= PUBLISH_INTERVAL_MS:
                last_publish = now
                reading = read_sensor()
                payload = reading if reading else {"error": "sensor_read_failed"}
                client.publish(TOPIC_DHT, json.dumps(payload).encode())
                print("已發布:", payload)

            # 警報中：蜂鳴器間歇響（每 0.2 秒切換一次）
            if alarm_active:
                buzzer_on = set_buzzer(not buzzer_on)

            time.sleep(0.2)

        except OSError as e:
            # WiFi 或 broker 斷線：清掉 client，下一圈重新連線
            print("連線中斷，", RECONNECT_DELAY_S, "秒後重連:", e)
            if client:
                safe_disconnect(client)
            client = None
            buzzer_on = set_buzzer(False)
            set_color(0, 0, 1)   # 藍燈：重新連線中
            time.sleep(RECONNECT_DELAY_S)


if __name__ == "__main__":
    main()
