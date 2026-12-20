# 衣櫃防霉監測系統

> 用 ESP32 ＋ DHT11 監測衣櫃溫濕度，超標時蜂鳴器響、RGB 燈轉紅、Dashboard 轉紅，並把資料存成 CSV 做統計。

- 課程：115-1 基礎程式設計（一）期末專題
- 學號／姓名：D1585008／阮韋誌

---

## 1. 專題名稱與一句話說明

**衣櫃防霉監測系統**：把溫濕度感測器放進衣櫃，濕度或溫度過高時立刻用聲音、燈號和網頁提醒，避免衣服發霉。

## 2. 解決的情境（使用者故事）

> 身為**一個長期住在潮濕台北的學生**，我希望**衣櫃溫度超過 30°C 或濕度超過 75% 時，蜂鳴器響、LED 亮紅燈、Dashboard 轉紅**，因為**一到梅雨季衣服就很容易發出霉味**。

**現況與痛點**：衣櫃門通常關著，濕度變高時看不出來，等聞到霉味或看到霉斑時衣服已經受損。

**功能需求**

| 類型 | 功能 |
|---|---|
| MVP（這次完成） | 每 5 秒量測溫濕度、超標時現場聲光警報、Dashboard 即時圖表與警報燈號、資料存 CSV、遠端控制警報、裝置離線顯示 |
| 未來工作 | 遲滯門檻避免反覆觸發、手機推播通知、改用自架 broker、加上外殼與除濕機聯動 |

## 3. 硬體清單（BOM）與接線表

| 元件 | 型號 | 數量 | 工作電壓 |
|---|---|---|---|
| 開發板 | ESP32 DevKit（ESP-WROOM-32，38 pin） | 1 | 3.3V（USB 5V 供電） |
| 溫濕度感測器 | DHT11 模組 | 1 | 3.3V |
| 蜂鳴器 | MH-FMD 無源蜂鳴器模組（低電位觸發） | 1 | 3.3V |
| 燈號 | RGB LED（共陰極） | 1 | 3.3V |
| 限流電阻 | 220Ω | 3 | — |
| 麵包板 | 全尺寸麵包板 | 1 | — |
| 杜邦線 | 公對公、公對母 | 若干 | — |
| 供電 | USB 線 | 1 | 5V |
| 固定件 | 雙面膠（把 DHT11 貼在衣櫃內側） | 若干 | — |

**接線表**

| 元件 | 元件腳位 | ESP32 腳位 | 電壓 | 備註 |
|---|---|---|---|---|
| DHT11 | + | 3V3（紅色電源軌） | 3.3V | |
| DHT11 | out | GPIO4 | 3.3V | 公對母杜邦線拉進衣櫃 |
| DHT11 | − | GND（藍色電源軌） | — | |
| 蜂鳴器 | VCC | 3V3 | 3.3V | |
| 蜂鳴器 | I/O | GPIO25 | 3.3V | PWM 2 kHz，低電位觸發 |
| 蜂鳴器 | GND | GND | — | |
| RGB LED | R | GPIO23 | 3.3V | 串 220Ω |
| RGB LED | G | GPIO22 | 3.3V | 串 220Ω |
| RGB LED | B | GPIO21 | 3.3V | 串 220Ω |
| RGB LED | 共陰極（最長腳） | GND | — | |

## 4. 系統架構圖與裝置爆炸圖

![系統與網路架構圖](docs/architecture.png)

![感測節點爆炸圖](docs/exploded_view.png)

**資料流**：DHT11 量測 → ESP32 透過 Wi-Fi 發布到 MQTT broker → 電腦端 Python 訂閱、判斷門檻、寫入 CSV → 超標時發布指令給 ESP32（蜂鳴器＋紅燈）與警報給 Node-RED → Dashboard 顯示圖表與燈號。

## 5. MQTT Topic 規劃表

Broker：`test.mosquitto.org:1883`，前綴 `course/115-1/D1585008/closet`

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
|---|---|---|---|---|---|
| `.../dht` | ESP32 → Broker | `{"temperature": 27, "humidity": 68}` | 0 | 否 | 每 5 秒上報；失敗時送 `{"error": "sensor_read_failed"}` |
| `.../cmd` | 電腦端／Dashboard → ESP32 | `alarm_on`、`alarm_off` | 1 | 是 | 控制蜂鳴器與 RGB LED |
| `.../alert` | 電腦端 → Dashboard | `{"level": "danger", "message": "濕度 81.0% 超過 75.0%"}` | 1 | 是 | Dashboard 燈號 |
| `.../status` | ESP32 → Broker（LWT） | `online`、`offline` | 1 | 是 | 裝置上線狀態 |

選擇理由與失效處理詳見 [docs/topics.md](docs/topics.md)。

## 6. 安裝與執行步驟

**需要**：Python（由 uv 管理）、[uv](https://docs.astral.sh/uv/)、Thonny、Node-RED（含 `node-red-dashboard`）

```bash
# 1. 下載專案並建立環境
git clone https://github.com/D1585008/115-1final.git
cd 115-1final
uv sync

# 2. 先跑自動化測試
uv run src/test_analysis.py

# 3. 執行電腦端監測程式（依提示輸入門檻，直接按 Enter 使用預設值）
uv run src/main.py
```

**ESP32**

1. 複製 `esp32/wifi_config.example.py` 為 `esp32/wifi_config.py`，填入 Wi-Fi 名稱與密碼
2. 用 Thonny 把 `esp32/main.py` 和 `esp32/wifi_config.py` 上傳到板子根目錄
3. 按 EN 重開機：RGB 燈藍色（連線中）→ 綠色（正常）

**Node-RED**

1. Manage palette 安裝 `node-red-dashboard`
2. Import `node-red/flow.json` → Deploy
3. 打開 `http://localhost:1880/ui`

## 7. 測試案例

| 編號 | 輸入／情境 | 預期輸出 | 結果 |
|---|---|---|---|
| T1 | 濕度超過 75%（對 DHT11 哈氣） | 送出 alarm_on；紅燈、蜂鳴器響；Dashboard 轉紅 | ✅ |
| T2 | 濕度恢復正常 | 送出 alarm_off；綠燈、蜂鳴器停 | ✅ |
| T3 | 邊界值：濕度剛好 75% | 判定正常（超過才警報） | ✅ |
| T4 | 溫度超過 30°C（手握感測器） | Dashboard 顯示溫度超標原因 | ✅ |
| T5 | 拔掉 DHT11 的 out 線 | ESP32 送出 error 不當機；電腦端略過該筆 | ✅ |
| T6 | Dashboard 按「測試警報」「關閉警報」 | ESP32 紅燈＋響／綠燈＋停 | ✅ |
| T7 | 拔掉 ESP32 電源 | 約 45 秒後 Dashboard 顯示 offline | ✅ |
| T8 | 電腦斷網後執行程式 | 遞迴重試 1、2、4、8、16 秒後放棄並正常結束 | ✅ |
| T9 | 門檻輸入 `abc`、`100` | 提示「請輸入數字」「超出範圍」並可重新輸入 | ✅ |
| T10 | `uv run src/test_analysis.py` | 所有測試通過 | ✅ |

## 8. 已知問題與未來工作

- **門檻附近反覆觸發**：溫度在 30／31°C 之間跳動時，警報會一直開關。未來加入遲滯（例如超過 30°C 才警報、降到 28°C 以下才解除）。
- **公共 broker**：`test.mosquitto.org` 任何人都能訂閱，只用學號區隔 topic；未來改用自架 Mosquitto 並加上帳密。
- **DHT11 精度有限**：溫度 ±2°C、濕度 ±5%，且開機第一次讀取常失敗（程式已處理）。
- **蜂鳴器音量**：無源蜂鳴器在 2 kHz 不一定最響，可再調整頻率。
- **外殼**：本次為原型，元件裝在麵包板上，DHT11 用杜邦線拉出、以雙面膠貼在衣櫃內側；未來可做紙盒或 3D 列印外殼保護元件。

## 參考資料與 AI 使用聲明

**參考資料**

- 課堂講義與 ESP32 接線圖
- MicroPython 文件：`machine.PWM`、`umqtt.simple`
- paho-mqtt 2.x 文件
- Node-RED Dashboard 文件

**AI 使用聲明**

- 工具：Claude（Anthropic）
- 用途：程式骨架（ESP32 端、電腦端模組拆分、Node-RED flow）、除錯（DHT11 逾時、ESP32 開機錯誤、broker 權限）、架構圖與爆炸圖、README 與投影片初稿
- 我自己做的修改與驗證：改用公共 broker；將 DHT11 接線改用公對母杜邦線，讓 DHT11 不用固定在板子上；麵包板接線與實機測試全部 10 個測試案例；依實際元件調整腳位；自己修改程式碼（改 topic 設定、調整 Node-RED 儀表的顏色區間）；測試時發現警報訊息不更新的問題。
- 發現資料無法傳上課堂 broker：ESP32 有連上，Shell 也印出 Connected to mqtt.clearsky.idv.tw，但還是無法將資料上傳到 broker，因此改用公共 broker。
