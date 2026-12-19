# MQTT Topic 規劃表

Broker：`test.mosquitto.org:1883`（公共 Mosquitto broker）
共同前綴：`course/115-1/D1585008/closet`

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
|---|---|---|---|---|---|
| `.../dht` | ESP32 → Broker | `{"temperature": 24, "humidity": 66}` | 0 | 否 | 每 5 秒上報一次；讀取失敗時送 `{"error": "sensor_read_failed"}` |
| `.../cmd` | 電腦／Dashboard → ESP32 | `alarm_on`、`alarm_off` | 1 | 是 | 控制 LED 與蜂鳴器 |
| `.../alert` | 電腦 → Dashboard | `{"level": "danger", "message": "濕度 78.0% 超過 75.0%"}` | 1 | 是 | Dashboard 燈號轉紅／綠 |
| `.../status` | ESP32 → Broker（LWT） | `online`、`offline` | 1 | 是 | 裝置上線狀態 |

## 選擇理由

- **dht 用 QoS 0、不 retain**：資料每 5 秒更新一次，掉一筆影響不大；不保留舊資料，避免重新連線時看到過期數值。
- **cmd 用 QoS 1、retain**：指令不能漏；retain 讓 ESP32 斷線重連後能立刻拿到最後的警報狀態。
- **alert 用 QoS 1、retain**：Dashboard 重新整理或重開時，能馬上顯示目前是正常還是警報。
- **status 用 LWT、retain**：ESP32 異常斷線時，broker 會自動發布 `offline`，Dashboard 就能顯示離線。

## 失效處理

| 狀況 | 處理方式 |
|---|---|
| Wi-Fi 斷線 | ESP32 主迴圈偵測到後，每 5 秒重新連線，不會當機 |
| Broker 連不上 | ESP32 捕捉 OSError 後重連；電腦端用遞迴指數退避重試 5 次（1、2、4、8、16 秒） |
| 感測器讀到錯誤 | ESP32 送出 `error` 訊息；電腦端略過該筆，不寫入 CSV；Dashboard 不畫圖 |
| ESP32 斷電 | LWT 觸發，Dashboard 顯示 `offline` |
