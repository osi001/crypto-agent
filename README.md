# Crypto Trench Researcher Agent

An autonomous AI agent that monitors crypto Twitter, scores tweets for alpha quality, and auto-posts the best insights to your account.

## What It Does

- Scrapes tweets from a curated list of crypto alpha accounts
- Filters by relevant keywords (gems, launches, narratives, whales, etc.)
- Uses **Groq (LLaMA 3.3 70B)** to score each tweet 1–10 for alpha quality
- Verifies mentioned tokens against **DexScreener**
- Auto-posts high-scoring alpha (score ≥ 8) to your Twitter account
- Queues lower-scoring posts (score ≥ 7) for manual review
- Runs on a configurable interval (default: every 30 minutes)

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment variables

Create a `.env` file in the project root:

```env
TWITTER_API_KEY=your_key
TWITTER_API_SECRET=your_secret
TWITTER_ACCESS_TOKEN=your_token
TWITTER_ACCESS_TOKEN_SECRET=your_token_secret
TWITTER_BEARER_TOKEN=your_bearer_token
GROQ_API_KEY=your_groq_key
ANTHROPIC_API_KEY=your_anthropic_key
```

### 3. Configure settings

Edit `config.py` to adjust:

| Setting | Default | Description |
|---|---|---|
| `CHECK_INTERVAL_MINUTES` | 30 | How often to run a research cycle |
| `MAX_POSTS_PER_DAY` | 100 | Daily post cap |
| `AUTO_POST_MIN_SCORE` | 8 | Score threshold for auto-posting |
| `MIN_ALPHA_SCORE` | 7 | Minimum score to queue a post |
| `SCRAPE_ACCOUNTS_PER_CYCLE` | 10 | Accounts scraped per cycle (rotates) |

## Usage

**Continuous mode** (runs on a loop):
```bash
python main.py
```

**Single cycle** (for Task Scheduler / cron):
```bash
python main.py --once
```

**Manual review dashboard** (approve/reject queued posts):
```bash
python review.py
```

## Alpha Scoring

| Score | Meaning |
|---|---|
| 1–3 | Noise / shilling — ignored |
| 4–6 | Interesting but not actionable — ignored |
| 7 | Queued for manual review |
| 8–10 | Auto-posted immediately |

## Project Structure

```
crypto-agent/
├── main.py            # Entry point, orchestrates the full pipeline
├── scraper.py         # Twitter scraping
├── analyzer.py        # Groq AI scoring
├── dexscreener.py     # Token verification via DexScreener API
├── approval_queue.py  # SQLite queue management
├── poster.py          # Twitter posting via Tweepy
├── review.py          # Manual review dashboard
├── config.py          # Settings and target accounts
└── requirements.txt
```

## Requirements

- Python 3.10+
- Groq API key (free tier works)
- Twitter Developer account with v2 API access
