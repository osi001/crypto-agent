from dotenv import load_dotenv
import os

load_dotenv()

TWITTER_API_KEY = os.getenv("TWITTER_API_KEY")
TWITTER_API_SECRET = os.getenv("TWITTER_API_SECRET")
TWITTER_ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN")
TWITTER_ACCESS_TOKEN_SECRET = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")
TWITTER_BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Agent settings
TARGET_ACCOUNTS = [
    # Core crypto alpha accounts
    "MoonDevOnYT", "traderkane", "CryptoCaesarTA", "AltcoinSensei",
    "aixbt_agent", "Web3Quant", "potionalpha", "VenomCrypto_",
    "gemsmorro", "AltcoinAce_X", "ZenRacc00n", "ElonTrades",
    "SignalLabsHQ", "PeanutDegen", "Lovrincrypto", "FullTiltDefi",
    "Bullrun_Gravano", "OnlyHades_", "Crypto_Man03", "CryptoDjip",
    "CryptoHub210", "crack01_", "mellometrics", "bitcoinape_",
    "TraderDiegoX", "msdewind", "Unique_calls", "BernieOnChain",
    "klik_evm", "catinvests", "tehcryptoking", "HawkOfCrypto",
    "PumpamentalsOG"
]
KEYWORDS = ["gem", "alpha", "launch", "stealth", "new token", "100x", "airdrop", "defi", "eth", "base", "solana", "degen", "whale", "narrative", "pump", "breakout"]
CHAINS = ["ethereum", "eth", "base", "solana", "sol", "arbitrum", "optimism"]

# Automation settings
CHECK_INTERVAL_MINUTES = 30
AUTO_POST = True                # Auto-post high scoring alpha
AUTO_POST_MIN_SCORE = 8         # Score 8+ auto-posts, 7 goes to manual queue
MAX_POSTS_PER_DAY = 100          # Max tweets per day
MIN_ALPHA_SCORE = 7             # Minimum score to even queue a post
SCRAPE_ACCOUNTS_PER_CYCLE = 10  # How many accounts to scrape per cycle (rotates)
