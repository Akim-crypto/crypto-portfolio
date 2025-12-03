import requests

COINGECKO_URL = "https://api.coingecko.com/api/v3/simple/price"

# Маппинг тикера портфеля -> id в CoinGecko
SYMBOL_TO_ID = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "SOL": "solana",
    "BNB": "binancecoin",
    "TRX": "tron",
    "DOGE": "dogecoin",
    # при желании добавляй свои
}


def fetch_prices_usd(symbols: list[str]) -> dict[str, float]:
    """Вернуть словарь symbol -> цена в USD по данным CoinGecko."""
    ids = [SYMBOL_TO_ID[s] for s in symbols if s in SYMBOL_TO_ID]
    if not ids:
        return {}

    params = {
        "ids": ",".join(ids),
        "vs_currencies": "usd",
    }
    resp = requests.get(COINGECKO_URL, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    prices: dict[str, float] = {}
    for sym in symbols:
        cid = SYMBOL_TO_ID.get(sym)
        if cid and cid in data and "usd" in data[cid]:
            prices[sym] = float(data[cid]["usd"])
    return prices
