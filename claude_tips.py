#!/usr/bin/env python3
import json
import sys
import time
import argparse
import importlib.util
import urllib.request
import urllib.error
from pathlib import Path

SETTINGS_PATH = Path.home() / ".claude" / "settings.json"


# ── HTTP helper ────────────────────────────────────────────────────────────────

def _get(url: str) -> dict | list:
    req = urllib.request.Request(url, headers={"User-Agent": "claude-tips/1.0"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())


# ── Built-in providers ─────────────────────────────────────────────────────────

def fetch_jokes(count: int = 10) -> list[str]:
    """Clean jokes from JokeAPI (no API key needed)."""
    tips = []
    while len(tips) < count:
        batch = min(count - len(tips), 10)
        amount = f"&amount={batch}" if batch > 1 else ""
        url = (
            f"https://v2.jokeapi.dev/joke/Any?type=single{amount}"
            "&blacklistFlags=nsfw,racist,sexist,explicit"
        )
        data = _get(url)
        if batch == 1:
            tips.append(data["joke"])
        else:
            tips.extend(j["joke"] for j in data.get("jokes", []))
    return tips[:count]


def fetch_quotes(count: int = 10) -> list[str]:
    """Inspirational quotes from ZenQuotes (no API key needed)."""
    data = _get("https://zenquotes.io/api/quotes")
    quotes = [f'"{q["q"]}" — {q["a"]}' for q in data]
    if len(quotes) < count:
        print(f"Note: ZenQuotes returned {len(quotes)} quotes (requested {count})")
    return quotes[:count]


def fetch_facts(count: int = 10) -> list[str]:
    """Random facts from UselessFacts (no API key needed, one request per fact)."""
    facts = []
    for i in range(count):
        print(f"  Fetching fact {i+1}/{count}...", end="\r")
        data = _get("https://uselessfacts.jsph.pl/api/v2/facts/random?language=en")
        facts.append(data["text"])
    print(" " * 40, end="\r")  # clear progress line
    return facts


PROVIDERS: dict[str, callable] = {
    "jokes": fetch_jokes,
    "quotes": fetch_quotes,
    "facts": fetch_facts,
}


# ── Settings helpers ───────────────────────────────────────────────────────────

def read_settings() -> dict:
    if SETTINGS_PATH.exists():
        text = SETTINGS_PATH.read_text().strip()
        return json.loads(text) if text else {}
    return {}


def write_settings(settings: dict):
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_PATH.write_text(json.dumps(settings, indent=2) + "\n")


def apply_tips(tips: list[str], exclude_default: bool = True):
    settings = read_settings()
    settings["spinnerTipsOverride"] = {
        "tips": tips,
        "excludeDefault": exclude_default,
    }
    settings.pop("spinnerTipsEnabled", None)  # make sure tips aren't disabled
    write_settings(settings)
    print(f"Updated {len(tips)} tips in {SETTINGS_PATH}")


def disable_tips():
    settings = read_settings()
    settings["spinnerTipsEnabled"] = False
    settings.pop("spinnerTipsOverride", None)
    write_settings(settings)
    print(f"Disabled all spinner tips in {SETTINGS_PATH}")


def reset_tips():
    settings = read_settings()
    settings.pop("spinnerTipsOverride", None)
    settings.pop("spinnerTipsEnabled", None)
    write_settings(settings)
    print(f"Restored default tips in {SETTINGS_PATH}")


# ── External provider loader ───────────────────────────────────────────────────

def load_provider_file(path: str, name: str) -> callable:
    spec = importlib.util.spec_from_file_location("_custom_provider", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "fetch"):
        print(f"Error: {path} must define a function named `fetch(count: int) -> list[str]`", file=sys.stderr)
        sys.exit(1)
    return mod.fetch


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Replace Claude Code spinner tips with live content.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  python claude_tips.py --provider jokes
  python claude_tips.py --provider quotes --count 15
  python claude_tips.py --provider facts --count 5
  python claude_tips.py --provider custom --tips "Tip one" "Tip two"
  python claude_tips.py --provider-file my_provider.py
  python claude_tips.py --watch --provider jokes --interval 3600
  python claude_tips.py --disable
  python claude_tips.py --reset
        """,
    )
    parser.add_argument(
        "--provider",
        choices=list(PROVIDERS.keys()) + ["custom"],
        default="jokes",
        help="Content provider (default: jokes)",
    )
    parser.add_argument(
        "--provider-file",
        metavar="FILE",
        help="Path to a Python file that defines fetch(count) -> list[str]",
    )
    parser.add_argument(
        "--count", type=int, default=10,
        help="Number of tips to fetch (default: 10)",
    )
    parser.add_argument(
        "--tips", nargs="+", metavar="TIP",
        help="Your custom tip strings (used with --provider custom)",
    )
    parser.add_argument(
        "--keep-default", action="store_true",
        help="Mix your tips with Claude's built-in tips instead of replacing",
    )
    parser.add_argument(
        "--watch", action="store_true",
        help="Keep running and refresh tips on --interval",
    )
    parser.add_argument(
        "--interval", type=int, default=3600,
        help="Refresh interval in seconds when --watch is set (default: 3600)",
    )
    parser.add_argument("--disable", action="store_true", help="Disable all spinner tips")
    parser.add_argument("--reset", action="store_true", help="Restore Claude's default tips")

    args = parser.parse_args()

    if args.disable:
        disable_tips()
        return

    if args.reset:
        reset_tips()
        return

    # resolve provider
    if args.provider_file:
        fetch_fn = load_provider_file(args.provider_file, args.provider)
    elif args.provider == "custom":
        if not args.tips:
            parser.error("--provider custom requires --tips 'tip one' 'tip two' ...")
        fetch_fn = None
    else:
        fetch_fn = PROVIDERS[args.provider]

    def run_once():
        if args.provider == "custom" and not args.provider_file:
            tips = args.tips
        else:
            label = args.provider_file or args.provider
            print(f"Fetching {args.count} tips from {label}...")
            try:
                tips = fetch_fn(args.count)
            except urllib.error.URLError as e:
                print(f"Error fetching tips: {e}", file=sys.stderr)
                sys.exit(1)
        apply_tips(tips, exclude_default=not args.keep_default)

    if args.watch:
        print(f"Watch mode: refreshing every {args.interval}s. Ctrl+C to stop.")
        while True:
            run_once()
            time.sleep(args.interval)
    else:
        run_once()


if __name__ == "__main__":
    main()
