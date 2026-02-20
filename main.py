import os
import sys
import logging
from datetime import datetime

os.chdir(os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv
load_dotenv(override=True)

from scraper import scrape_accounts, filter_by_keywords
from analyzer import analyze_batch
from dexscreener import verify_tokens_in_tweet
from approval_queue import init_db, add_to_queue, show_queue, approve_post, can_post_today, get_posts_today
from poster import post_tweet, process_approved_posts
from config import (TARGET_ACCOUNTS, CHECK_INTERVAL_MINUTES, AUTO_POST,
                    AUTO_POST_MIN_SCORE, MAX_POSTS_PER_DAY, MIN_ALPHA_SCORE)
from rich import print as rprint

# Setup logging
LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, f"agent_{datetime.now().strftime('%Y%m%d')}.log")),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def run_research_cycle():
    """Main research cycle - scrape, analyze, queue, auto-post"""
    rprint("\n[bold cyan]==============================[/bold cyan]")
    rprint(f"[bold cyan]Research Cycle - {datetime.now().strftime('%Y-%m-%d %H:%M')}[/bold cyan]")
    rprint("[bold cyan]==============================[/bold cyan]")

    posts_today = get_posts_today()
    rprint(f"[dim]Posts today: {posts_today}/{MAX_POSTS_PER_DAY}[/dim]")

    if not can_post_today(MAX_POSTS_PER_DAY):
        rprint("[yellow]Daily post limit reached. Skipping this cycle.[/yellow]")
        logger.info("Daily post limit reached, skipping cycle")
        return

    # Step 1: Scrape tweets (auto-rotates accounts)
    rprint("\n[bold]Step 1: Scraping tweets...[/bold]")
    tweets = scrape_accounts()

    if not tweets:
        rprint("[yellow]No new tweets found this cycle.[/yellow]")
        logger.info("No new tweets found")
        return

    # Step 2: Keyword filter
    rprint("\n[bold]Step 2: Keyword filtering...[/bold]")
    filtered = filter_by_keywords(tweets)

    if not filtered:
        rprint("[yellow]No tweets matched keywords. Analyzing top tweets anyway...[/yellow]")
        filtered = tweets[:5]

    # Step 3: AI analysis
    rprint("\n[bold]Step 3: AI Analysis (Groq)...[/bold]")
    high_alpha = analyze_batch(filtered)

    if not high_alpha:
        rprint("[yellow]No high-alpha tweets found this cycle.[/yellow]")
        logger.info("No high alpha found")
        return

    # Step 4: Token verification + queue
    rprint("\n[bold]Step 4: Verifying tokens & queuing...[/bold]")
    for analysis in high_alpha:
        tweet_text = analysis['original_tweet'].get('text', '')
        token_data = verify_tokens_in_tweet(tweet_text)
        add_to_queue(analysis, token_data)

    # Step 5: Auto-post high scoring alpha
    if AUTO_POST:
        rprint("\n[bold]Step 5: Auto-posting...[/bold]")
        import sqlite3
        conn = sqlite3.connect("crypto_agent.db")
        c = conn.cursor()

        # Get pending posts that score >= AUTO_POST_MIN_SCORE
        c.execute("""SELECT id, suggested_post, alpha_score FROM queue
                     WHERE status = 'pending' AND alpha_score >= ?
                     ORDER BY alpha_score DESC""", (AUTO_POST_MIN_SCORE,))
        auto_posts = c.fetchall()
        conn.close()

        if auto_posts:
            remaining_today = MAX_POSTS_PER_DAY - get_posts_today()
            posts_to_send = auto_posts[:remaining_today]

            rprint(f"[cyan]Auto-posting {len(posts_to_send)} tweets (score >= {AUTO_POST_MIN_SCORE})...[/cyan]")

            for post_id, text, score in posts_to_send:
                if not can_post_today(MAX_POSTS_PER_DAY):
                    rprint("[yellow]Daily limit reached mid-cycle, stopping.[/yellow]")
                    break

                rprint(f"\n[cyan]Posting (score {score}): {text[:80]}...[/cyan]")
                approve_post(post_id)
                success = post_tweet(text)
                if success:
                    from approval_queue import mark_posted
                    mark_posted(post_id)
                    logger.info(f"Auto-posted: {text[:80]}")
                else:
                    logger.error(f"Failed to post: {text[:80]}")

                import time
                time.sleep(5)  # spacing between posts
        else:
            rprint("[dim]No tweets scored high enough for auto-post.[/dim]")

        # Show remaining pending (lower score) for manual review
        import sqlite3
        conn = sqlite3.connect("crypto_agent.db")
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM queue WHERE status = 'pending'")
        pending_count = c.fetchone()[0]
        conn.close()

        if pending_count > 0:
            rprint(f"\n[yellow]{pending_count} lower-score posts in queue for manual review[/yellow]")

    rprint("\n[bold green]Research cycle complete![/bold green]")
    logger.info(f"Cycle complete. Posts today: {get_posts_today()}/{MAX_POSTS_PER_DAY}")


def run_once():
    """Run a single cycle (for Task Scheduler)"""
    init_db()
    rprint("[bold magenta]Crypto Trench Researcher - Single Cycle[/bold magenta]")
    rprint(f"[cyan]Accounts: {len(TARGET_ACCOUNTS)} | Auto-post: {AUTO_POST} (score >= {AUTO_POST_MIN_SCORE}) | Max/day: {MAX_POSTS_PER_DAY}[/cyan]")
    run_research_cycle()
    rprint("\n[bold green]Done. Next run scheduled via Task Scheduler.[/bold green]")


def run_loop():
    """Run in continuous loop with scheduler"""
    from apscheduler.schedulers.blocking import BlockingScheduler

    init_db()
    rprint("[bold magenta]Crypto Trench Researcher - Continuous Mode[/bold magenta]")
    rprint(f"[cyan]Accounts: {len(TARGET_ACCOUNTS)} | Interval: {CHECK_INTERVAL_MINUTES}min | Auto-post: {AUTO_POST} (score >= {AUTO_POST_MIN_SCORE}) | Max/day: {MAX_POSTS_PER_DAY}[/cyan]")

    # Run once immediately
    run_research_cycle()

    # Then schedule
    scheduler = BlockingScheduler()
    scheduler.add_job(run_research_cycle, 'interval', minutes=CHECK_INTERVAL_MINUTES)
    rprint(f"\n[green]Scheduler running every {CHECK_INTERVAL_MINUTES} minutes...[/green]")
    rprint("[dim]Press Ctrl+C to stop[/dim]")

    try:
        scheduler.start()
    except KeyboardInterrupt:
        rprint("\n[red]Agent stopped.[/red]")


if __name__ == "__main__":
    if "--once" in sys.argv:
        run_once()
    else:
        run_loop()
