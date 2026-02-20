import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv
load_dotenv(override=True)

from approval_queue import init_db, show_queue
from poster import manual_review, process_approved_posts
from rich import print as rprint

if __name__ == "__main__":
    init_db()
    rprint("[bold magenta]Alpha Review Dashboard[/bold magenta]")
    manual_review()
