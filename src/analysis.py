"""感測資料的解析、門檻判斷與統計。"""
import json


def parse_reading(raw_payload):
    """把 MQTT 收到的 bytes 解析成讀數 dict。

    Args:
        raw_payload: ESP32 傳來的 JSON bytes，例如 b'{"temperature": 24, "humidity": 66}'

    Returns:
        {"temperature": float, "humidity": float}；格式錯誤或感測器失敗時回傳 None
    """
    try:
        data = json.loads(raw_payload)
        if "error" in data:
            return None
        return {
            "temperature": float(data["temperature"]),
            "humidity": float(data["humidity"]),
        }
    except (ValueError, KeyError, TypeError):
        return None


def check_threshold(reading, temp_limit, humi_limit):
    """判斷一筆讀數是否超過門檻。

    Args:
        reading: parse_reading() 回傳的 dict
        temp_limit: 溫度上限（°C）
        humi_limit: 濕度上限（%）

    Returns:
        (is_danger, reasons)：是否超標，以及超標原因的 list
    """
    reasons = []
    if reading["temperature"] > temp_limit:
        reasons.append(f"溫度 {reading['temperature']:.1f}°C 超過 {temp_limit:.1f}°C")
    if reading["humidity"] > humi_limit:
        reasons.append(f"濕度 {reading['humidity']:.1f}% 超過 {humi_limit:.1f}%")
    return len(reasons) > 0, reasons


def calc_stats(history, key):
    """計算歷史資料中某個欄位的平均、最大、最小值。

    Args:
        history: 讀數 dict 組成的 list
        key: "temperature" 或 "humidity"

    Returns:
        {"count", "avg", "max", "min"}；沒有資料時回傳 None
    """
    values = [row[key] for row in history]
    if not values:
        return None
    return {
        "count": len(values),
        "avg": sum(values) / len(values),
        "max": max(values),
        "min": min(values),
    }
