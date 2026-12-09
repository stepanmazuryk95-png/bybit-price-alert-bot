
import requests
import time

BYBIT_URL = "https://api.bybit.com"
TELEGRAM_TOKEN = "9127818975:AAET9wqAuJ9j35_rzijmO38TiM2j0DTdTxE"
CHAT_ID = "814193544"

sent = set()

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, data={
        "chat_id": CHAT_ID,
        "text": message
    })

def check_market():
    url = BYBIT_URL + "/v5/market/tickers"
    response = requests.get(url, params={
        "category": "linear"
response = requests.get(url, params=params, timeout=20)

print("Bybit status:", response.status_code)
print("Bybit response:", response.text[:500])

response.raise_for_status()
data = response.json()

print("HTTP status:", response.status_code)
print("Bybit response:", response.text[:500])

response.raise_for_status()
data = response.json()

    tickers = response["result"]["list"]
    tickers.sort(
        key=lambda x: float(x["turnover24h"]),
        reverse=True
    )

    for coin in tickers[:50]:
        symbol = coin["symbol"]

        if not symbol.endswith("USDT"):
            continue

        try:
            data = requests.get(
                BYBIT_URL + "/v5/market/kline",
                params={
                    "category": "linear",
                    "symbol": symbol,
                    "interval": "5",
                    "limit": 2
                }
            ).json()

            candles = data["result"]["list"]

            if len(candles) < 2:
                continue

            candle = candles[1]
            open_price = float(candle[1])
            close_price = float(candle[4])

            if open_price <= 0:
                continue

            drop = (close_price - open_price) / open_price * 100

            key = symbol + str(candle[0])

            if drop <= -10 and key not in sent:
                sent.add(key)

                send_telegram(
                    f"🚨 BYBIT PRICE ALERT\n\n"
                    f"Монета: {symbol}\n"
                    f"Падіння: {drop:.2f}%\n"
                    f"Таймфрейм: 5 хв"
                )

            time.sleep(0.12)

        except Exception as e:
            print(symbol, e)

while True:
    check_market()
    time.sleep(60)
