"""MQTT 連線相關：建立 client、遞迴重試連線。"""
import time

import paho.mqtt.client as mqtt

MAX_RETRY = 5


def create_client():
    """建立 paho-mqtt 2.x 的 client。

    Returns:
        mqtt.Client 物件
    """
    return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)


def connect_with_retry(client, host, port, attempt=0):
    """用「指數退避」遞迴重試連線到 broker。

    第 n 次失敗後等待 2**n 秒（1, 2, 4, 8, 16 秒）再呼叫自己重試。

    終止條件：
        1. 連線成功 → 回傳 True
        2. attempt 達到 MAX_RETRY → 回傳 False

    Args:
        client: mqtt.Client
        host: broker 位址
        port: broker 埠號
        attempt: 目前是第幾次嘗試（從 0 開始）

    Returns:
        連線成功回傳 True，超過重試次數回傳 False
    """
    if attempt >= MAX_RETRY:                     # 終止條件 2
        print(f"[失敗] 已重試 {MAX_RETRY} 次，放棄連線")
        return False
    try:
        client.connect(host, port, keepalive=60)
        print(f"[成功] 已連線到 {host}:{port}")
        return True                              # 終止條件 1
    except OSError as e:
        wait = 2 ** attempt
        print(f"[重試] 第 {attempt + 1} 次連線失敗（{e}），{wait} 秒後重試")
        time.sleep(wait)
        return connect_with_retry(client, host, port, attempt + 1)   # 遞迴
