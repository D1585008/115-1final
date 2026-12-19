"""衣櫃防霉監測系統：電腦端主程式。

流程：訂閱 ESP32 的溫濕度 → 存 CSV → 判斷門檻
     → 狀態改變時 publish 指令給 ESP32、publish 警報給 Dashboard
執行：uv run src/main.py，按 Ctrl+C 結束並顯示統計
"""
import json
import time

import config
import storage
from analysis import parse_reading, check_threshold, calc_stats
from mqtt_handler import create_client, connect_with_retry


def ask_float(prompt, default, low, high):
    """在 CLI 詢問一個數字，驗證範圍，直接按 Enter 使用預設值。

    Args:
        prompt: 提示文字
        default: 預設值
        low, high: 允許的範圍

    Returns:
        使用者輸入（或預設）的 float
    """
    while True:
        text = input(f"{prompt}（{low}~{high}，Enter 使用預設 {default}）：").strip()
        if text == "":
            return default
        try:
            value = float(text)
        except ValueError:
            print("  請輸入數字")
            continue
        if low <= value <= high:
            return value
        print(f"  超出範圍，請輸入 {low}~{high}")


def print_stats(history):
    """把歷史資料的統計印出來。"""
    if not history:
        print("目前沒有歷史資料")
        return
    for key, name, unit in [("temperature", "溫度", "°C"), ("humidity", "濕度", "%")]:
        s = calc_stats(history, key)
        print(f"{name}：平均 {s['avg']:.1f}{unit}，最高 {s['max']:.1f}{unit}，"
              f"最低 {s['min']:.1f}{unit}（共 {s['count']} 筆）")


def main():
    print("=== 衣櫃防霉監測系統 ===")
    temp_limit = ask_float("溫度上限 °C", config.DEFAULT_TEMP_LIMIT, 0, 50)
    humi_limit = ask_float("濕度上限 %", config.DEFAULT_HUMI_LIMIT, 20, 95)
    print(f"門檻：溫度 > {temp_limit:.1f}°C 或 濕度 > {humi_limit:.1f}% 時警報\n")

    history = storage.load_history(config.DATA_FILE)
    print("歷史資料統計：")
    print_stats(history)
    print()

    state = {"danger": None}   # 上一次的警報狀態，用來偵測「改變」

    def on_connect(client, userdata, flags, reason_code, properties):
        client.subscribe(config.TOPIC_DHT, qos=0)
        client.subscribe(config.TOPIC_STATUS, qos=1)
        print(f"已訂閱 {config.TOPIC_DHT}")

    def on_message(client, userdata, msg):
        if msg.topic == config.TOPIC_STATUS:
            print(f"[裝置狀態] {msg.payload.decode(errors='ignore')}")
            return

        reading = parse_reading(msg.payload)
        if reading is None:
            print("[警告] 收到無效資料或感測器讀取失敗，略過")
            return

        history.append(reading)
        storage.save_reading(config.DATA_FILE, reading)

        is_danger, reasons = check_threshold(reading, temp_limit, humi_limit)
        mark = "⚠ 超標" if is_danger else "正常"
        print(f"溫度 {reading['temperature']:5.1f}°C  濕度 {reading['humidity']:5.1f}%  [{mark}]")

        # 只在狀態改變時發送，避免一直重複發指令
        if is_danger != state["danger"]:
            state["danger"] = is_danger
            command = "alarm_on" if is_danger else "alarm_off"
            client.publish(config.TOPIC_CMD, command, qos=1, retain=True)
            alert = {
                "level": "danger" if is_danger else "normal",
                "message": "；".join(reasons) if is_danger else "衣櫃環境正常",
            }
            client.publish(config.TOPIC_ALERT, json.dumps(alert, ensure_ascii=False),
                           qos=1, retain=True)
            print(f"  → 送出指令 {command}")

    client = create_client()
    client.on_connect = on_connect
    client.on_message = on_message

    if not connect_with_retry(client, config.MQTT_BROKER, config.MQTT_PORT):
        print("無法連線到 broker，程式結束")
        return

    client.loop_start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n結束監測，本次統計：")
        print_stats(history)
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
