import sqlite3
import json
from datetime import datetime, date
from rich import print as rprint
from rich.table import Table
from rich.console import Console

console = Console()
DB_PATH = "crypto_agent.db"

def init_db():
    """Initialize the SQLite database"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS queue (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        suggested_post TEXT,
        alpha_score REAL,
        alpha_type TEXT,
        chain TEXT,
        summary TEXT,
        original_tweet TEXT,
        token_data TEXT,
        status TEXT DEFAULT 'pending',
        created_at TEXT,
        posted_at TEXT
    )''')
    conn.commit()
    conn.close()


def add_to_queue(analysis: dict, token_data: list = None):
    """Add an analyzed tweet to the approval queue"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Check for duplicate suggested_post text
    c.execute("SELECT id FROM queue WHERE suggested_post = ?", (analysis.get('suggested_post', ''),))
    if c.fetchone():
        conn.close()
        rprint(f"[dim]  Skipped duplicate: {analysis.get('summary', '')[:50]}...[/dim]")
        return

    c.execute('''INSERT INTO queue
        (suggested_post, alpha_score, alpha_type, chain, summary, original_tweet, token_data, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)''',
        (
            analysis.get('suggested_post', ''),
            analysis.get('alpha_score', 0),
            analysis.get('alpha_type', ''),
            analysis.get('chain', ''),
            analysis.get('summary', ''),
            json.dumps(analysis.get('original_tweet', {})),
            json.dumps(token_data or []),
            datetime.now().isoformat()
        )
    )
    conn.commit()
    conn.close()
    rprint(f"[green]Added to queue: {analysis.get('summary', '')}[/green]")


def get_pending() -> list:
    """Get all pending posts awaiting approval"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM queue WHERE status = 'pending' ORDER BY alpha_score DESC")
    rows = c.fetchall()
    conn.close()
    return rows


def get_posts_today() -> int:
    """Count how many posts were made today"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    today = date.today().isoformat()
    c.execute("SELECT COUNT(*) FROM queue WHERE status = 'posted' AND posted_at LIKE ?", (f"{today}%",))
    count = c.fetchone()[0]
    conn.close()
    return count


def can_post_today(max_per_day: int) -> bool:
    """Check if we haven't hit the daily limit"""
    return get_posts_today() < max_per_day


def approve_post(post_id: int):
    """Mark a post as approved"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE queue SET status = 'approved' WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()


def mark_posted(post_id: int):
    """Mark a post as posted"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE queue SET status = 'posted', posted_at = ? WHERE id = ?",
              (datetime.now().isoformat(), post_id))
    conn.commit()
    conn.close()


def reject_post(post_id: int):
    """Reject a post"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE queue SET status = 'rejected' WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()


def show_queue():
    """Display the pending queue in a nice table"""
    pending = get_pending()
    if not pending:
        rprint("[yellow]No pending posts in queue[/yellow]")
        return

    table = Table(title="Pending Alpha Queue")
    table.add_column("ID", style="cyan")
    table.add_column("Score", style="green")
    table.add_column("Chain", style="yellow")
    table.add_column("Type", style="magenta")
    table.add_column("Summary", style="white")
    table.add_column("Suggested Post", style="blue")

    for row in pending:
        table.add_row(
            str(row[0]),
            str(row[2]),
            str(row[4]),
            str(row[3]),
            str(row[5])[:50] + "...",
            str(row[1])[:60] + "..."
        )

    console.print(table)
