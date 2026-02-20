import requests
from rich import print as rprint

DEXSCREENER_API = "https://api.dexscreener.com/latest/dex"

def search_token(query: str) -> dict:
    """Search for a token on Dexscreener"""
    try:
        url = f"{DEXSCREENER_API}/search?q={query}"
        response = requests.get(url, timeout=10)
        data = response.json()

        if data and 'pairs' in data and len(data['pairs']) > 0:
            # get top result
            pair = data['pairs'][0]
            return {
                'found': True,
                'name': pair.get('baseToken', {}).get('name', 'Unknown'),
                'symbol': pair.get('baseToken', {}).get('symbol', 'Unknown'),
                'price_usd': pair.get('priceUsd', 'N/A'),
                'volume_24h': pair.get('volume', {}).get('h24', 'N/A'),
                'liquidity': pair.get('liquidity', {}).get('usd', 'N/A'),
                'chain': pair.get('chainId', 'Unknown'),
                'dex': pair.get('dexId', 'Unknown'),
                'url': pair.get('url', '')
            }
        return {'found': False}

    except Exception as e:
        rprint(f"[red]Dexscreener error: {e}[/red]")
        return {'found': False}


def extract_tickers(text: str) -> list:
    """Extract $TICKER mentions from tweet text"""
    import re
    tickers = re.findall(r'\$([A-Za-z]{2,10})', text)
    return list(set(tickers))


def verify_tokens_in_tweet(tweet_text: str) -> list:
    """Find and verify any tokens mentioned in a tweet"""
    tickers = extract_tickers(tweet_text)
    results = []

    for ticker in tickers:
        rprint(f"[cyan]Checking ${ticker} on Dexscreener...[/cyan]")
        data = search_token(ticker)
        if data['found']:
            rprint(f"[green]${ticker} found - Price: ${data['price_usd']} | Liquidity: ${data['liquidity']}[/green]")
            results.append({'ticker': ticker, **data})

    return results
