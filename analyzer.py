from groq import Groq
import json
from config import GROQ_API_KEY
from rich import print as rprint

client = Groq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = """You are a crypto alpha researcher and trench analyst.
Your job is to evaluate tweets for valuable crypto alpha - early information about:
- New token launches or stealth launches
- Narrative shifts in the market
- Whale movements or insider info
- New DeFi protocols or opportunities
- Cross-chain opportunities (ETH, Base, Solana, Arbitrum etc)
- Airdrops or farming opportunities

You score tweets from 1-10 on alpha quality:
- 1-3: noise, shilling, low quality
- 4-6: interesting but not actionable
- 7-10: high quality alpha, actionable

Always respond in valid JSON format only. No extra text before or after the JSON."""

def analyze_tweet(tweet: dict) -> dict:
    """Use Groq (LLaMA) to score and analyze a tweet for alpha quality"""
    try:
        prompt = f"""Analyze this tweet for crypto alpha value:

Account: @{tweet['account']}
Tweet: {tweet['text']}
Likes: {tweet['likes']}
Retweets: {tweet['retweets']}

Return JSON with this exact structure:
{{
    "alpha_score": <1-10>,
    "alpha_type": "<token_launch|narrative|whale_move|defi|airdrop|other>",
    "chain": "<eth|base|solana|arbitrum|other|unknown>",
    "summary": "<one sentence summary of the alpha>",
    "suggested_post": "<a punchy tweet to post on your account sharing this alpha, max 240 chars>",
    "reasoning": "<why you scored it this way>"
}}

Return ONLY the JSON object, nothing else."""

        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.3,
            max_completion_tokens=500,
            response_format={"type": "json_object"},
        )

        response_text = chat_completion.choices[0].message.content
        result = json.loads(response_text)
        result['original_tweet'] = tweet
        return result

    except json.JSONDecodeError as e:
        rprint(f"[red]JSON parse error: {e}[/red]")
        return None
    except Exception as e:
        rprint(f"[red]Analysis error: {e}[/red]")
        return None


def analyze_batch(tweets: list) -> list:
    """Analyze a list of tweets and return high-scoring ones"""
    from config import MIN_ALPHA_SCORE
    results = []

    for tweet in tweets:
        rprint(f"[cyan]Analyzing tweet from @{tweet['account']}...[/cyan]")
        result = analyze_tweet(tweet)
        if result and result.get('alpha_score', 0) >= MIN_ALPHA_SCORE:
            rprint(f"[green]HIGH ALPHA! Score: {result['alpha_score']}/10 - {result['summary']}[/green]")
            results.append(result)
        elif result:
            rprint(f"[dim]  Score: {result['alpha_score']}/10 - skipped (below threshold)[/dim]")

    rprint(f"\n[yellow]High alpha tweets found: {len(results)}[/yellow]")
    return results
