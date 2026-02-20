import time
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from approval_queue import mark_posted, get_pending, approve_post, reject_post, show_queue
from rich import print as rprint
import sqlite3
import json

DB_PATH = "crypto_agent.db"

# Dedicated Chrome profile for the agent (won't conflict with your normal Chrome)
AGENT_PROFILE_DIR = os.path.join(os.path.dirname(__file__), "agent_chrome_profile")


def get_browser():
    """Launch Chrome with a dedicated agent profile. First run requires X login."""
    options = Options()
    options.add_argument(f"--user-data-dir={AGENT_PROFILE_DIR}")
    options.add_argument("--no-first-run")
    options.add_argument("--no-default-browser-check")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])

    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        return driver
    except Exception as e:
        rprint(f"[red]Browser launch error: {e}[/red]")
        return None


def post_tweet(text: str) -> bool:
    """Post a tweet via browser automation"""
    driver = None
    try:
        rprint("[cyan]Launching browser...[/cyan]")
        driver = get_browser()
        if not driver:
            return False

        # Go to X home first (not compose, to avoid overlay issues)
        driver.get("https://x.com/home")
        rprint("[cyan]Navigating to X...[/cyan]")
        time.sleep(5)

        # Check if logged in
        if "login" in driver.current_url.lower():
            rprint("[yellow]Not logged in! Please log in to X in the browser window.[/yellow]")
            rprint("[yellow]Waiting up to 5 minutes...[/yellow]")
            for i in range(60):
                time.sleep(5)
                if "login" not in driver.current_url.lower():
                    rprint("[green]Login detected![/green]")
                    break
            else:
                rprint("[red]Login timeout[/red]")
                driver.quit()
                return False
            time.sleep(3)

        # Dismiss any overlays/popups by pressing Escape
        from selenium.webdriver.common.action_chains import ActionChains
        ActionChains(driver).send_keys(Keys.ESCAPE).perform()
        time.sleep(1)

        # Find the compose box on the home page ("What is happening?!")
        rprint("[cyan]Finding compose box...[/cyan]")
        try:
            compose_box = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]'))
            )
        except Exception:
            # Fallback: navigate to compose URL
            rprint("[dim]Trying compose URL...[/dim]")
            driver.get("https://x.com/compose/tweet")
            time.sleep(4)
            # Dismiss overlay via JS
            driver.execute_script("""
                document.querySelectorAll('[class*="r-1p0dtai"]').forEach(el => el.remove());
            """)
            time.sleep(1)
            compose_box = WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]'))
            )

        # Click via JavaScript to bypass any overlays
        driver.execute_script("arguments[0].click();", compose_box)
        time.sleep(1)

        # Focus the compose box properly before typing
        driver.execute_script("arguments[0].focus();", compose_box)
        time.sleep(0.5)

        # Type using JavaScript clipboard paste (most reliable method)
        driver.execute_script("""
            const el = arguments[0];
            el.focus();
            const dt = new DataTransfer();
            dt.setData('text/plain', arguments[1]);
            el.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
        """, compose_box, text)
        time.sleep(1)

        # Verify text was typed, fallback to ActionChains if empty
        typed = driver.execute_script("return arguments[0].textContent;", compose_box)
        if not typed or len(typed.strip()) < 5:
            rprint("[dim]  Paste method failed, using keyboard...[/dim]")
            compose_box.click()
            time.sleep(0.5)
            actions = ActionChains(driver)
            actions.send_keys(text)
            actions.perform()
            time.sleep(1)

        rprint(f"[cyan]Tweet typed: {text[:80]}...[/cyan]")
        time.sleep(2)

        # Find and click the Post button via JavaScript
        post_button = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="tweetButton"], [data-testid="tweetButtonInline"]'))
        )
        driver.execute_script("arguments[0].click();", post_button)
        rprint("[green]Tweet posted successfully![/green]")
        time.sleep(5)

        driver.quit()
        return True

    except Exception as e:
        rprint(f"[red]Error posting tweet: {e}[/red]")
        if driver:
            try:
                driver.quit()
            except:
                pass
        return False


def process_approved_posts():
    """Post all approved posts"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM queue WHERE status = 'approved'")
    approved = c.fetchall()
    conn.close()

    if not approved:
        rprint("[yellow]No approved posts to send[/yellow]")
        return

    for post in approved:
        post_id = post[0]
        text = post[1]
        rprint(f"\n[cyan]Posting: {text[:80]}...[/cyan]")
        success = post_tweet(text)
        if success:
            mark_posted(post_id)
        time.sleep(5)  # wait between posts


def manual_review():
    """Interactive CLI approval interface"""
    show_queue()
    pending = get_pending()

    if not pending:
        return

    rprint("\n[bold yellow]Enter post ID to review, or 'q' to quit[/bold yellow]")

    while True:
        choice = input("\nPost ID (or 'q' to quit): ").strip()
        if choice.lower() == 'q':
            break

        try:
            post_id = int(choice)
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("SELECT * FROM queue WHERE id = ?", (post_id,))
            post = c.fetchone()
            conn.close()

            if not post:
                rprint("[red]Post not found[/red]")
                continue

            rprint(f"\n[bold]--- Post #{post_id} ---[/bold]")
            rprint(f"[green]Alpha Score:[/green] {post[2]}/10")
            rprint(f"[yellow]Chain:[/yellow] {post[4]}")
            rprint(f"[magenta]Type:[/magenta] {post[3]}")
            rprint(f"[white]Summary:[/white] {post[5]}")
            rprint(f"\n[blue]Suggested Tweet:[/blue]")
            rprint(f"[bold]{post[1]}[/bold]")

            original = json.loads(post[6])
            rprint(f"\n[dim]Original tweet by @{original.get('account', 'unknown')}:[/dim]")
            rprint(f"[dim]{original.get('text', '')[:200]}[/dim]")

            action = input("\n[A]pprove / [R]eject / [S]kip? ").strip().lower()
            if action == 'a':
                approve_post(post_id)
                rprint("[green]Approved! Posting now...[/green]")
                success = post_tweet(post[1])
                if success:
                    mark_posted(post_id)
                else:
                    rprint("[red]Failed to post. Will retry later.[/red]")
            elif action == 'r':
                reject_post(post_id)
                rprint("[red]Rejected.[/red]")

        except ValueError:
            rprint("[red]Invalid input[/red]")
