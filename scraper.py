import json
import os
import time
import random
from config import KEYWORDS, TARGET_ACCOUNTS, SCRAPE_ACCOUNTS_PER_CYCLE
from rich import print as rprint

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
TWEETS_FILE = os.path.join(DATA_DIR, "scraped_tweets.json")
CYCLE_FILE = os.path.join(DATA_DIR, "scrape_cycle.json")
SEEN_FILE = os.path.join(DATA_DIR, "seen_tweets.json")

# Reuse the agent's Chrome profile from poster
AGENT_PROFILE_DIR = os.path.join(os.path.dirname(__file__), "agent_chrome_profile")


def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def get_seen_tweets() -> set:
    """Load set of tweet links we've already processed"""
    ensure_data_dir()
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r") as f:
            return set(json.load(f))
    return set()


def save_seen_tweets(seen: set):
    """Save seen tweet links"""
    ensure_data_dir()
    # Keep only last 5000 to prevent file from growing forever
    seen_list = list(seen)[-5000:]
    with open(SEEN_FILE, "w") as f:
        json.dump(seen_list, f)


def get_next_accounts() -> list:
    """Rotate through accounts so we don't scrape the same ones every time"""
    ensure_data_dir()
    cycle_data = {"index": 0}
    if os.path.exists(CYCLE_FILE):
        with open(CYCLE_FILE, "r") as f:
            cycle_data = json.load(f)

    start = cycle_data.get("index", 0) % len(TARGET_ACCOUNTS)
    end = start + SCRAPE_ACCOUNTS_PER_CYCLE
    accounts = TARGET_ACCOUNTS[start:end]

    # Wrap around if needed
    if len(accounts) < SCRAPE_ACCOUNTS_PER_CYCLE:
        accounts += TARGET_ACCOUNTS[:SCRAPE_ACCOUNTS_PER_CYCLE - len(accounts)]

    # Save next index
    cycle_data["index"] = end % len(TARGET_ACCOUNTS)
    with open(CYCLE_FILE, "w") as f:
        json.dump(cycle_data, f)

    return accounts


def scrape_with_browser(accounts: list, limit: int = 5) -> list:
    """Scrape tweets from accounts using Selenium browser automation"""
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager

    all_tweets = []

    options = Options()
    options.add_argument(f"--user-data-dir={AGENT_PROFILE_DIR}")
    options.add_argument("--no-first-run")
    options.add_argument("--no-default-browser-check")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--headless=new")  # Run headless for automation
    options.add_argument("--window-size=1280,900")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])

    driver = None
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)

        for account in accounts:
            rprint(f"[cyan]Scraping @{account}...[/cyan]")
            try:
                driver.get(f"https://x.com/{account}")
                time.sleep(4)

                # Scroll down to load tweets
                driver.execute_script("window.scrollBy(0, 800);")
                time.sleep(2)

                # Extract tweets via JavaScript
                tweet_data = driver.execute_script("""
                    const tweets = [];
                    document.querySelectorAll('article[data-testid="tweet"]').forEach(el => {
                        const textEl = el.querySelector('[data-testid="tweetText"]');
                        const text = textEl ? textEl.innerText : '';
                        let account = '';
                        for (const link of el.querySelectorAll('a[href^="/"]')) {
                            const href = link.getAttribute('href');
                            if (href && href.match(/^\\/[A-Za-z0-9_]+$/) && !href.includes('/status')) {
                                account = href.replace('/', ''); break;
                            }
                        }
                        const timeEl = el.querySelector('time');
                        const date = timeEl ? timeEl.getAttribute('datetime') : '';
                        const linkEl = el.querySelector('a[href*="/status/"]');
                        const link = linkEl ? 'https://x.com' + linkEl.getAttribute('href') : '';
                        const likeEl = el.querySelector('[data-testid="like"] span, [data-testid="unlike"] span');
                        const rtEl = el.querySelector('[data-testid="retweet"] span');
                        let likes = likeEl ? (parseInt(likeEl.textContent) || 0) : 0;
                        let retweets = rtEl ? (parseInt(rtEl.textContent) || 0) : 0;
                        if (text) tweets.push({ account, text, date, likes, retweets, link });
                    });
                    return tweets.slice(0, arguments[0]);
                """, limit)

                if tweet_data:
                    rprint(f"[green]  Got {len(tweet_data)} tweets from @{account}[/green]")
                    all_tweets.extend(tweet_data)
                else:
                    rprint(f"[yellow]  No tweets found for @{account}[/yellow]")

                # Random delay between accounts to avoid detection
                time.sleep(random.uniform(1.5, 3.5))

            except Exception as e:
                rprint(f"[red]  Error scraping @{account}: {e}[/red]")
                continue

    except Exception as e:
        rprint(f"[red]Browser error: {e}[/red]")
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass

    return all_tweets


def scrape_accounts(accounts: list = None, limit: int = 5) -> list:
    """Main scrape function - uses browser automation with account rotation"""
    if accounts is None or len(accounts) == 0:
        accounts = get_next_accounts()

    rprint(f"[cyan]Scraping {len(accounts)} accounts this cycle...[/cyan]")

    # Get previously seen tweets
    seen = get_seen_tweets()

    # Scrape with browser
    raw_tweets = scrape_with_browser(accounts, limit)

    # Filter out already-seen tweets
    new_tweets = []
    for tweet in raw_tweets:
        tweet_id = tweet.get('link', tweet.get('text', '')[:50])
        if tweet_id not in seen:
            new_tweets.append(tweet)
            seen.add(tweet_id)

    # Save seen tweets
    save_seen_tweets(seen)

    # Save to file for persistence
    save_scraped_tweets(new_tweets)

    rprint(f"[green]Total NEW tweets this cycle: {len(new_tweets)} (filtered {len(raw_tweets) - len(new_tweets)} duplicates)[/green]")
    return new_tweets


def save_scraped_tweets(tweets: list):
    """Save tweets to JSON file"""
    ensure_data_dir()
    with open(TWEETS_FILE, "w", encoding="utf-8") as f:
        json.dump(tweets, f, indent=2, ensure_ascii=False)


def filter_by_keywords(tweets: list) -> list:
    """Pre-filter tweets that contain relevant keywords"""
    filtered = []
    for tweet in tweets:
        text_lower = tweet['text'].lower()
        if any(kw.lower() in text_lower for kw in KEYWORDS):
            filtered.append(tweet)
    rprint(f"[yellow]Tweets after keyword filter: {len(filtered)} / {len(tweets)}[/yellow]")
    return filtered
