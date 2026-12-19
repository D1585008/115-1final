"""把讀數存成 CSV，以及讀回歷史資料。"""
import csv
from datetime import datetime

FIELDS = ["time", "temperature", "humidity"]


def save_reading(path, reading):
    """把一筆讀數附加到 CSV 檔，檔案不存在時自動建立並寫入標題列。

    Args:
        path: CSV 檔路徑（pathlib.Path）
        reading: {"temperature": float, "humidity": float}

    Returns:
        寫入成功回傳 True，失敗回傳 False
    """
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        is_new = not path.exists()
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            if is_new:
                writer.writeheader()
            writer.writerow({
                "time": datetime.now().isoformat(timespec="seconds"),
                "temperature": reading["temperature"],
                "humidity": reading["humidity"],
            })
        return True
    except OSError as e:
        print(f"[錯誤] 無法寫入 {path}：{e}")
        return False


def load_history(path):
    """讀取 CSV 中所有歷史讀數。

    Args:
        path: CSV 檔路徑

    Returns:
        讀數 dict 的 list；檔案不存在或格式錯誤的列會被略過
    """
    history = []
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                try:
                    history.append({
                        "time": row["time"],
                        "temperature": float(row["temperature"]),
                        "humidity": float(row["humidity"]),
                    })
                except (KeyError, ValueError):
                    continue   # 壞掉的一列就跳過
    except FileNotFoundError:
        pass
    return history
