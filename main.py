
import os
import time
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

# =========================
# НАЛАШТУВАННЯ
# =========================

TELEGRAM_TOKEN = os.getenv("9127818975:AAET9wqAuJ9j35_rzijmO38TiM2j0DTdTxE")
CHAT_ID = os.getenv("814193544")

BYBIT_URL = "https://api.bybit.com"

DROP_PERCENT = 10.0
CHECK_INTERVAL = 60
COOLDOWN = 300

MAX_WORKERS = 5

sent_alerts = {}

# =========================
# TELEGRAM
# =========================

def send_telegram(message):
    if not TELEGRAM_TOKEN or not CHAT_ID:
        print("ERROR: Telegram credentials missing")
        return

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

    try:
        response = requests.post(
            url,
            json={
                "chat_id": CHAT_ID,
                "text": message,
                "parse_mode": "HTML"
            },
            timeout=15
        )

        response.raise_for_status()
        print("Telegram message sent")

    except Exception as e:
        print("Telegram error:", e)


# =========================
# BYBIT: ОТРИМАННЯ МОНЕТ
# =========================

def get_tickers():

    url = f"{BYBIT_URL}/v5/market/tickers"

    params = {
        "category": "linear"
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        print("Bybit status:", response.status_code)

        response.raise_for_status()

        data = response.json()

        if data.get("retCode") != 0:
            print("Bybit API error:", data)
            return []

        tickers = data["result"]["list"]

        tickers = [
            x for x in tickers
            if x["symbol"].endswith("USDT")
            and float(x.get("lastPrice", 0)) > 0
        ]

        tickers.sort(
            key=lambda x: float(x["turnover24h"]),
            reverse=True
        )

        return tickers

    except Exception as e:
        print("Ticker error:", e)
        return []


# =========================
# ПЕРЕВІРКА ПАДІННЯ ЗА 5 ХВ
# =========================

def check_coin(ticker):

    symbol = ticker["symbol"]

    try:

        current_price = float(ticker["lastPrice"])

        url = f"{BYBIT_URL}/v5/market/kline"

        params = {
            "category": "linear",
            "symbol": symbol,
            "interval": "1",
            "limit": 10
        }

        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        data = response.json()

        if data.get("retCode") != 0:
            return None

        candles = data["result"]["list"]

        if not candles:
            return None

        candles = sorted(
            candles,
            key=lambda x: int(x[0])
        )

        target_time = int(time.time() * 1000) - 300000

        old_candle = None

        for candle in candles:
            if int(candle[0]) <= target_time:
                old_candle = candle

        if old_candle is None:
            return None

        old_price = float(old_candle[1])

        if old_price <= 0:
            return None

        change = (
            (current_price - old_price)
            / old_price
        ) * 100

        if change <= -DROP_PERCENT:

            return {
                "symbol": symbol,
                "old_price": old_price,
                "current_price": current_price,
                "change": change
            }

    except Exception as e:
        print(f"Error {symbol}: {e}")

    return None


# =========================
# СКАНУВАННЯ РИНКУ
# =========================

def scan_market():

    print("Scanning Bybit market...")

    tickers = get_tickers()

    if not tickers:
        print("No tickers received")
        return

    print("Coins found:", len(tickers))

    now = time.time()

    with ThreadPoolExecutor(
        max_workers=MAX_WORKERS
    ) as executor:

        futures = [
            executor.submit(check_coin, ticker)
            for ticker in tickers
        ]

        for future in as_completed(futures):

            result = future.result()

            if not result:
                continue

            symbol = result["symbol"]

            last_sent = sent_alerts.get(symbol, 0)

            if now - last_sent < COOLDOWN:
                continue

            message = (
                "🚨 <b>BYBIT PRICE ALERT</b>\n\n"
                f"🪙 Монета: <b>{symbol}</b>\n"
                f"📉 Падіння: <b>{result['change']:.2f}%</b>\n"
                f"💰 Було: {result['old_price']}\n"
                f"💰 Стало: {result['current_price']}\n\n"
                "⏱ Період: приблизно 5 хвилин"
            )

            send_telegram(message)

            sent_alerts[symbol] = now

            print("ALERT:", symbol, result["change"])


# =========================
# ГОЛОВНИЙ ЦИКЛ
# =========================

def main():

    print("BYBIT TELEGRAM BOT STARTED")

    send_telegram(
        "🟢 Bybit Price Alert Bot запущений!"
    )

    while True:

        try:
            scan_market()

        except Exception as e:
            print("Main error:", e)

        print("Waiting 60 seconds...")

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
