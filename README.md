# claude-tips

Replace the default Claude Code spinner tips with live content from the internet — jokes, quotes, random facts, your own list, or any custom source.

## What it does

While Claude is thinking, it shows a tip like `Tip: Connect Claude to your IDE · /ide`. This tool replaces those with whatever you want.

## Setup

```bash
cd claude-tips
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
# jokes (clean, family-friendly)
python claude_tips.py --provider jokes

# inspirational quotes
python claude_tips.py --provider quotes

# random facts
python claude_tips.py --provider facts

# your own list
python claude_tips.py --provider custom --tips "Tip one" "Tip two" "Tip three"

# fetch more tips
python claude_tips.py --provider jokes --count 20

# mix with Claude's default tips instead of replacing
python claude_tips.py --provider quotes --keep-default

# auto-refresh every hour (keeps tips fresh)
python claude_tips.py --provider jokes --watch --interval 3600

# disable all tips entirely
python claude_tips.py --disable

# restore Claude's default tips
python claude_tips.py --reset
```

## Built-in providers

| Provider | Source | API key needed |
|----------|--------|----------------|
| `jokes`  | [JokeAPI](https://jokeapi.dev) | No |
| `quotes` | [ZenQuotes](https://zenquotes.io) | No |
| `facts`  | [UselessFacts](https://uselessfacts.jsph.pl) | No |
| `custom` | Your own list via `--tips` | No |

## Adding your own provider

Create a Python file that defines a function with this signature:

```python
# my_provider.py
def fetch(count: int) -> list[str]:
    # return a list of strings
    return ["tip one", "tip two"]
```

Then register it:

```python
# add to claude_tips.py PROVIDERS dict
from my_provider import fetch as my_fetch
PROVIDERS["myprovider"] = my_fetch
```

Or pass it directly via `--provider-file`:

```bash
python claude_tips.py --provider-file my_provider.py --provider myprovider
```

## Auto-refresh on login

Add this to your `~/.zshrc` to refresh tips every time you open a terminal:

```zsh
(cd ~/claude-tips && .venv/bin/python claude_tips.py --provider jokes --count 15 &)
```

Or set up a cron job to refresh hourly:

```bash
0 * * * * cd ~/claude-tips && .venv/bin/python claude_tips.py --provider jokes --count 15
```

## How it works

Updates `~/.claude/settings.json` with `spinnerTipsOverride` — a native Claude Code setting. No monkey-patching or process injection.

```json
{
  "spinnerTipsOverride": {
    "tips": ["Why did the API return 418? It's a teapot.", "..."],
    "excludeDefault": true
  }
}
```

## File structure

```
claude-tips/
├── claude_tips.py       # main script + built-in providers
├── requirements.txt
├── .env.example         # for providers that need API keys
└── README.md
```

## CLI flags

| Flag | Default | Description |
|------|---------|-------------|
| `--provider` | `jokes` | Content provider to use |
| `--count` | `10` | Number of tips to fetch |
| `--tips` | — | Custom tip strings (with `--provider custom`) |
| `--keep-default` | false | Mix with Claude's built-in tips |
| `--watch` | false | Keep running and refresh on interval |
| `--interval` | `3600` | Refresh interval in seconds (watch mode) |
| `--provider-file` | — | Path to a Python file with a custom provider |
| `--disable` | — | Disable all spinner tips |
| `--reset` | — | Restore Claude's default tips |
