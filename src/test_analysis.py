"""analysis.py 的簡單自動化測試：uv run src/test_analysis.py"""
from analysis import parse_reading, check_threshold, calc_stats


def test_parse_reading():
    """正常 JSON、感測器錯誤、壞掉的資料。"""
    assert parse_reading(b'{"temperature": 24, "humidity": 66}') == {
        "temperature": 24.0, "humidity": 66.0}
    assert parse_reading(b'{"error": "sensor_read_failed"}') is None
    assert parse_reading(b"not json") is None
    assert parse_reading(b'{"temperature": 24}') is None


def test_check_threshold():
    """邊界值：剛好等於門檻不算超標。"""
    assert check_threshold({"temperature": 30, "humidity": 75}, 30, 75)[0] is False
    assert check_threshold({"temperature": 31, "humidity": 50}, 30, 75)[0] is True
    danger, reasons = check_threshold({"temperature": 31, "humidity": 80}, 30, 75)
    assert danger is True and len(reasons) == 2


def test_calc_stats():
    history = [{"temperature": 20, "humidity": 60},
               {"temperature": 30, "humidity": 80}]
    s = calc_stats(history, "temperature")
    assert s == {"count": 2, "avg": 25.0, "max": 30, "min": 20}
    assert calc_stats([], "humidity") is None


if __name__ == "__main__":
    test_parse_reading()
    test_check_threshold()
    test_calc_stats()
    print("所有測試通過 ✅")
