#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SOX 半導體 25 大成分股即時追蹤 — 後端伺服器
僅使用 Python 標準函式庫，無需安裝任何套件。

資料來源：
  - 即時報價（價格／漲跌／PE／市值）：CNBC Quote API（批次一次取全部 25 支）
  - 歷史日線（圖表）：stockanalysis.com（PDF 原始數據來源）

用法：python3 server.py [port]   （預設 port 8787）
"""
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", "8787"))

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")

QUOTES_TTL = 20       # 報價快秒數
HISTORY_TTL = 600     # 歷史數據快取秒數

with open(os.path.join(BASE_DIR, "stocks.json"), encoding="utf-8") as f:
    STOCKS = json.load(f)["stocks"]
TICKERS = [s["ticker"] for s in STOCKS]

_cache = {}
_lock = threading.Lock()


def _http_get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def _get_json(url, timeout=20):
    return json.loads(_http_get(url, timeout))


def _num(x):
    """'1,339.74' / '-8.01%' / 96.69 -> float; 失敗回 None"""
    if x is None:
        return None
    try:
        return float(str(x).replace(",", "").replace("%", "").strip())
    except (TypeError, ValueError):
        return None


def _parse_mktcap(text):
    """"3.345T" -> 3345000000000.0"""
    if not text:
        return None
    m = re.match(r"^([\d.]+)\s*([TBMK]?)$", str(text).strip(), re.IGNORECASE)
    if not m:
        return None
    mult = {"T": 1e12, "B": 1e9, "M": 1e6, "K": 1e3, "": 1.0}[m.group(2).upper()]
    return float(m.group(1)) * mult


def _cached(key, ttl, producer):
    with _lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < ttl:
            return hit[1], True
    value = producer()
    with _lock:
        _cache[key] = (time.time(), value)
    return value, False


# ---------------------------------------------------------------- 即時報價
def _fetch_quotes_cnbc():
    syms = "|".join(TICKERS)
    url = ("https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol"
           "?symbols=" + syms +
           "&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json")
    data = _get_json(url, timeout=25)
    raw = data["FormattedQuoteResult"]["FormattedQuote"]
    by_symbol = {q.get("symbol"): q for q in raw if isinstance(q, dict)}
    quotes = []
    for s in STOCKS:
        q = by_symbol.get(s["ticker"])
        if not q:
            continue
        quotes.append({
            "ticker": s["ticker"],
            "name": s["name"],
            "weight": s["weight"],
            "price": _num(q.get("last")),
            "change": _num(q.get("change")),
            "changePct": _num(q.get("change_pct")),
            "pe": _num(q.get("pe")),
            "forwardPe": _num(q.get("fpe")),
            "eps": _num(q.get("eps")),
            "marketCapText": q.get("mktcapView") or None,
            "marketCap": _parse_mktcap(q.get("mktcapView")),
            "dayHigh": _num(q.get("high")),
            "dayLow": _num(q.get("low")),
            "week52High": _num(q.get("yrhiprice")),
            "week52Low": _num(q.get("yrloprice")),
            "volume": _num(q.get("volume")),
            "beta": _num(q.get("beta")),
            "quoteTime": q.get("last_timedate") or None,
            "currency": q.get("currencyCode") or "USD",
        })
    if not quotes:
        raise RuntimeError("CNBC 回傳空資料")
    return {
        "ok": True,
        "source": "CNBC 即時報價",
        "updatedAt": time.strftime("%Y-%m-%d %H:%M:%S %z"),
        "quotes": quotes,
    }


def _fetch_quotes_stockanalysis():
    """CNBC 失敗時的備援：逐支取 stockanalysis.com 報價（無 PE／市值）"""
    quotes = []
    for s in STOCKS:
        try:
            d = _get_json("https://stockanalysis.com/api/quotes/s/" + s["ticker"].lower())
            q = d.get("data") or {}
            quotes.append({
                "ticker": s["ticker"],
                "name": s["name"],
                "weight": s["weight"],
                "price": q.get("p"),
                "change": q.get("c"),
                "changePct": q.get("cp"),
                "pe": None,
                "forwardPe": None,
                "eps": None,
                "marketCapText": None,
                "marketCap": None,
                "dayHigh": q.get("h"),
                "dayLow": q.get("l"),
                "week52High": q.get("h52"),
                "week52Low": q.get("l52"),
                "volume": q.get("v"),
                "beta": None,
                "quoteTime": q.get("u"),
                "currency": "USD",
            })
        except Exception:
            continue
    if not quotes:
        raise RuntimeError("備援資料來源亦無回應")
    return {
        "ok": True,
        "source": "stockanalysis.com（CNBC 無法連線之備援，PE／市值暫缺）",
        "updatedAt": time.strftime("%Y-%m-%d %H:%M:%S %z"),
        "quotes": quotes,
    }


def produce_quotes():
    try:
        return _fetch_quotes_cnbc()
    except Exception as e1:
        try:
            fb = _fetch_quotes_stockanalysis()
            fb["warning"] = "CNBC 即時報價連線失敗（%s），已改用備援來源" % e1
            return fb
        except Exception as e2:
            return {"ok": False, "error": "所有資料來源均無法連線：%s / %s" % (e1, e2)}


# ---------------------------------------------------------------- 歷史日線
def produce_history(ticker):
    d = _get_json("https://stockanalysis.com/api/symbol/s/%s/history?range=5y" % ticker, timeout=25)
    data = d.get("data")
    first = None
    if isinstance(data, dict):
        raw = data.get("data") or []
        first = (data.get("other") or {}).get("firstChartDate")
    else:
        raw = data or []
    rows = [
        {"t": r.get("t"), "o": r.get("o"), "h": r.get("h"),
         "l": r.get("l"), "c": r.get("c"), "v": r.get("v")}
        for r in raw if r.get("t") and r.get("c") is not None
    ]
    rows.sort(key=lambda r: r["t"])  # 由舊到新
    return {"ok": True, "symbol": ticker, "firstChartDate": first, "rows": rows}


# ---------------------------------------------------------------- HTTP 服務
class Handler(BaseHTTPRequestHandler):
    server_version = "SOXTracker/1.0"

    def log_message(self, fmt, *args):  # 精簡 log
        sys.stderr.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def do_GET(self):
        path = urlparse(self.path).path
        try:
            if path in ("/", "/index.html"):
                with open(os.path.join(BASE_DIR, "index.html"), "rb") as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            elif path == "/api/status":
                self._json(200, {"ok": True, "tickers": len(TICKERS)})
            elif path == "/api/quotes":
                data, _hit = _cached("quotes", QUOTES_TTL, produce_quotes)
                self._json(200 if data.get("ok") else 502, data)
            elif path.startswith("/api/history/"):
                ticker = path.rsplit("/", 1)[-1].upper()
                if ticker not in TICKERS:
                    self._json(404, {"ok": False, "error": "未知代號：%s" % ticker})
                    return
                try:
                    data, _hit = _cached("hist:" + ticker, HISTORY_TTL,
                                         lambda t=ticker: produce_history(t))
                    self._json(200, data)
                except Exception as e:
                    self._json(502, {"ok": False, "error": "無法取得 %s 歷史數據：%s" % (ticker, e)})
            else:
                self._json(404, {"ok": False, "error": "Not found"})
        except BrokenPipeError:
            pass
        except Exception as e:
            try:
                self._json(500, {"ok": False, "error": str(e)})
            except Exception:
                pass


def main():
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print("SOX 追蹤伺服器啟動：http://localhost:%d" % PORT)
    print("Tracking %d stocks | quotes TTL %ss | history TTL %ss" % (len(TICKERS), QUOTES_TTL, HISTORY_TTL))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n伺服器關閉")


if __name__ == "__main__":
    main()
