
import requests
import time

BYBIT_URL = "https://api.bybit.com"

# ВСТАВ СВОЇ ДАНІ
TELEGRAM_TOKEN = "9127818975:AAET9wqAuJ9j35_rzijmO38TiM2j0DTdTxE"
CHAT_ID = "814193544"

DROP_THRESHOLD = -10
CHECK_INTERVAL = 60

alerted_coins = set()


def get_market_data():
    url = f"{BYBIT_URL}/v5/market/tickers"

    params = {
        "category": "linear"
    }

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    try:
        data = response.json()
    except requests.exceptions.JSONDecodeError:
        print("Bybit returned invalid JSON:")
        print(response.text[:1000])
        raise

    if data.get("retCode") != 0:
        raise Exception(f"Bybit API error: {data}")

    return data["result"]["list"]


def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

    payload = {
        "chat_id": CHAT_ID,
        "text": message
    }

    response = requests.post(
        url,
        json=payload,
        timeout=20
    )

    response.raise_for_status()

    result = response.json()

    if not result.get("ok"):
        raise Exception(f"Telegram error: {result}")


def check_market():
    coins = get_market_data()

    for coin in coins:
        symbol = coin["symbol"]

        if not symbol.endswith("USDT"):
            continue

        change = float(coin["price24hPcnt"]) * 100

        if change <= DROP_THRESHOLD:

            if symbol not in alerted_coins:

                message = (
                    f"🔴 BYBIT PRICE ALERT\n\n"
                    f"Монета: {symbol}\n"
                    f"Падіння за 24 години: {change:.2f}%\n"
                    f"Ціна: {coin['lastPrice']} USDT"
                )

                send_telegram(message)

                alerted_coins.add(symbol)

                print(f"Alert sent: {symbol} {change:.2f}%")

        else:
            alerted_coins.discard(symbol)


def main():
    print("BYBIT BOT STARTED")

    while True:
        try:
            check_market()
            print("Market checked successfully")

        except Exception as error:
            print(f"ERROR: {error}")

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
