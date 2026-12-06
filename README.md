# sox-tracker

![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

A real-time web dashboard for the **top 25 constituents of the PHLX Semiconductor Index (SOX)** — the holdings behind the iShares Semiconductor ETF (SOXX). Track live **stock prices, P/E ratios, and market caps**, with interactive price charts and multi-stock comparison.

**Zero build step, zero dependencies**: a pure Python-standard-library backend plus a vanilla-JS/canvas frontend. Clone it, run one command, done.

![Dashboard](screenshots/dashboard.png)

![Chart view](screenshots/chart.png)

*Top: live dashboard. Bottom: NVDA daily chart opened via the shareable link `/?stock=NVDA`.*

## Features

- **Live quotes table** — price, change, change %, trailing P/E, forward P/E, market cap, 52-week position gauge, volume, index weight
- **Auto-refresh** every 20 s / 30 s / 1 / 2 / 5 minutes, with green/red flash on price changes
- **Single-stock chart** — 1M / 3M / 6M / 1Y / 5Y / All daily history with crosshair + tooltip (date, price, volume)
- **Multi-stock comparison** — normalize up to 5 stocks to a 0% baseline to compare relative strength
- **Shareable deep links** — `/?stock=NVDA` opens that stock's chart directly
- **Resilient data layer** — server-side caching (quotes 20 s, history 10 min) and an automatic fallback source if the primary one is unreachable

## Quick start

Requires **Python 3.8+** (standard library only — nothing to install).

```bash
python3 server.py          # then open http://localhost:8787
python3 server.py 9000     # custom port
```

On macOS you can also double-click `start.command` — it starts the server and opens your browser.

## Architecture

```
stocks.json   # the 25 constituents: ticker, company name, index weight
server.py     # stdlib HTTP server — serves the UI and two JSON APIs
index.html    # dashboard UI: table + canvas charts, no external libraries
```

### API

| Endpoint | Description |
|---|---|
| `GET /api/quotes` | Batch quote for all 25 stocks (price, change, P/E, market cap, 52-week range, volume, beta…) |
| `GET /api/history/<TICKER>` | Up to 5 years of daily OHLCV for charts |
| `GET /api/status` | Health check |

## Data sources

| Data | Source |
|---|---|
| Real-time quotes (price / P/E / market cap) | [CNBC Quote API](https://www.cnbc.com/q/semiconductors/) |
| Daily history (charts) | [stockanalysis.com](https://stockanalysis.com/etf/soxx/holdings/) |
| Constituent list | Top 25 SOXX holdings by weight, per `PHLX_SOX_Constituents.pdf` (updated Dec 3, 2026) |

Quotes may be delayed by up to ~15 minutes. If the primary source is rate-limited, the app automatically falls back to the secondary one (P/E and market cap may be temporarily missing).

## Disclaimer

For informational and educational purposes only. **Not investment advice.** Do your own research.

## License

[MIT](LICENSE)

---

# sox-tracker（繁中）

**PHLX 半導體指數（SOX）前 25 大成分股**的即時追蹤網頁——也就是 iShares 半導體 ETF（SOXX）的持股。即時掌握**股價、本市盈率（PE）、市值**，並附互動式價格圖表與多股對比。

**免建置、免依賴**：後端只用 Python 標準函式庫，前端是原生 JS + Canvas。Clone 下来跑一個指令就能用。

## 功能

- **即時報價表格**：股價、漲跌、漲跌 %、PE（TTM）、遠期 PE、市值、52 週位置滑軌、成交量、指數權重
- **自動更新**：可選 20 秒／30 秒／1／2／5 分鐘，價格變動時閃光提示
- **單股圖表**：1M／3M／6M／1Y／5Y／全部 日線，滑鼠十字線 + 詳細數據
- **多股對比**：最多 5 支標準化為 0% 基準，比較相對強弱
- **可分享連結**：`/?stock=NVDA` 直接開啟該股圖表
- **資料韌性**：伺服器端快取（報價 20 秒、歷史 10 分鐘），主要來源失联時自動切換備援

## 快速開始

只需 **Python 3.8+**（標準函式庫，無需安裝任何套件）：

```bash
python3 server.py          # 開啟 http://localhost:8787
python3 server.py 9000     # 自訂埠
```

macOS 也可以兩擊 `start.command`，會自動啟動伺服器並開啟瀏覽器。

## 檔案結構

```
stocks.json   # 25 支成分股：代號、公司、指數權重
server.py     # 標準函式庫 HTTP 伺服器——服務網頁與兩個 JSON API
index.html    # 儀表板 UI：表格 + Canvas 圖表，無外部函式庫
```

### API

| 端點 | 說明 |
|---|---|
| `GET /api/quotes` | 25 支股票批次報價（股價、漲跌、PE、市值、52 週、成交量、Beta…） |
| `GET /api/history/<TICKER>` | 最多 5 年日線 OHLCV（圖表用） |
| `GET /api/status` | 健康檢查 |

## 資料來源

| 資料 | 來源 |
|---|---|
| 即時報價（股價／PE／市值） | [CNBC Quote API](https://www.cnbc.com/q/semiconductors/) |
| 歷史日線（圖表） | [stockanalysis.com](https://stockanalysis.com/etf/soxx/holdings/) |
| 成分股清單 | SOXX 前 25 大持股（依權重），来自 `PHLX_SOX_Constituents.pdf`（2026-12-03 更新） |

報價可能延遲約 15 分鐘。主要來源限流時，App 會自動改用備援來源（PE／市值可能暫時缺少）。

## 免責聲明

僅供資訊與學習用途，**非投資建議**，投資前請自行研究。

## 授權

[MIT](LICENSE)
