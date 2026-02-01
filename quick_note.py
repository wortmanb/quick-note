#!/usr/bin/env python3
"""quick-note — Append timestamped notes to daily markdown files."""

import argparse
import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

__version__ = "1.0.0"

# --- Config ---

DEFAULT_NOTES_DIR = os.path.expanduser("~/clawd/memory")
DEFAULT_TIMEZONE = "America/New_York"
CONFIG_PATH = Path.home() / ".config" / "quick-note" / "config.toml"


def load_config() -> dict:
    """Load config from ~/.config/quick-note/config.toml if it exists."""
    config = {
        "notes_dir": DEFAULT_NOTES_DIR,
        "timezone": DEFAULT_TIMEZONE,
    }
    if CONFIG_PATH.exists():
        try:
            import tomllib
            with open(CONFIG_PATH, "rb") as f:
                user_config = tomllib.load(f)
            if "notes_dir" in user_config:
                config["notes_dir"] = os.path.expanduser(user_config["notes_dir"])
            if "timezone" in user_config:
                config["timezone"] = user_config["timezone"]
        except Exception as e:
            print(f"Warning: Could not parse config at {CONFIG_PATH}: {e}", file=sys.stderr)
    return config


# --- Helpers ---

def resolve_date(date_str: str | None, tz: ZoneInfo) -> datetime:
    """Resolve a date string to a datetime. Supports 'today', 'yesterday', or YYYY-MM-DD."""
    now = datetime.now(tz)
    if date_str is None or date_str == "today":
        return now
    if date_str == "yesterday":
        return now - timedelta(days=1)
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=tz)
    except ValueError:
        print(f"Error: Invalid date '{date_str}'. Use YYYY-MM-DD, 'today', or 'yesterday'.", file=sys.stderr)
        sys.exit(1)


def note_file(notes_dir: str, dt: datetime) -> Path:
    """Return the path to the note file for a given date."""
    return Path(notes_dir) / f"{dt.strftime('%Y-%m-%d')}.md"


def ensure_file(path: Path, dt: datetime) -> None:
    """Create the note file with a header if it doesn't exist."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        header = f"# Notes — {dt.strftime('%Y-%m-%d')}\n"
        path.write_text(header)


def format_entry(text: str, tag: str | None, tz: ZoneInfo) -> str:
    """Format a note entry with timestamp and optional tag."""
    now = datetime.now(tz)
    time_str = now.strftime("%H:%M")
    if tag:
        return f"- **{time_str}** [{tag.upper()}] — {text}\n"
    return f"- **{time_str}** — {text}\n"


# --- Commands ---

def cmd_add(args, config):
    """Add a note to a daily file."""
    tz = ZoneInfo(config["timezone"])
    dt = resolve_date(args.date, tz)
    path = note_file(config["notes_dir"], dt)
    ensure_file(path, dt)

    text = " ".join(args.text)
    entry = format_entry(text, args.tag, tz)

    with open(path, "a") as f:
        f.write(entry)

    tag_display = f" [{args.tag.upper()}]" if args.tag else ""
    print(f"✓ Added{tag_display} to {path.name}")


def cmd_list(args, config):
    """List notes for a given day."""
    tz = ZoneInfo(config["timezone"])
    date_str = args.date_arg if args.date_arg else "today"
    dt = resolve_date(date_str, tz)
    path = note_file(config["notes_dir"], dt)

    if not path.exists():
        print(f"No notes for {dt.strftime('%Y-%m-%d')}.")
        return

    content = path.read_text()
    print(content.rstrip())


def cmd_search(args, config):
    """Search all note files for a keyword."""
    notes_dir = Path(config["notes_dir"])
    if not notes_dir.exists():
        print("No notes directory found.")
        return

    pattern = re.compile(re.escape(args.keyword), re.IGNORECASE)
    found = 0

    for path in sorted(notes_dir.glob("????-??-??.md")):
        for i, line in enumerate(path.read_text().splitlines(), 1):
            if pattern.search(line):
                # Highlight match
                highlighted = pattern.sub(lambda m: f"\033[1;33m{m.group()}\033[0m", line)
                print(f"\033[36m{path.stem}\033[0m:{i}  {highlighted}")
                found += 1

    if found == 0:
        print(f"No matches for '{args.keyword}'.")
    else:
        print(f"\n{found} match{'es' if found != 1 else ''} found.")


def cmd_tags(args, config):
    """List all tags used across all note files."""
    notes_dir = Path(config["notes_dir"])
    if not notes_dir.exists():
        print("No notes directory found.")
        return

    tag_pattern = re.compile(r"\[([A-Z]+)\]")
    tag_counts: dict[str, int] = {}

    for path in sorted(notes_dir.glob("????-??-??.md")):
        for line in path.read_text().splitlines():
            for match in tag_pattern.finditer(line):
                tag = match.group(1)
                tag_counts[tag] = tag_counts.get(tag, 0) + 1

    if not tag_counts:
        print("No tags found.")
        return

    for tag, count in sorted(tag_counts.items(), key=lambda x: -x[1]):
        print(f"  [{tag}] — {count} note{'s' if count != 1 else ''}")


# --- CLI ---

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="note",
        description="Append timestamped notes to daily markdown files.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="command")

    # Add (default when no subcommand and text is given)
    add_parser = sub.add_parser("add", help="Add a note (also the default action)")
    add_parser.add_argument("-d", "--date", default=None, help="Date: YYYY-MM-DD, 'today', 'yesterday'")
    add_parser.add_argument("-t", "--tag", default=None, help="Tag: todo, idea, decision, or any custom tag")
    add_parser.add_argument("text", nargs="+", help="Note text")

    # List
    list_parser = sub.add_parser("list", help="Show notes for a day")
    list_parser.add_argument("date_arg", nargs="?", default=None, help="Date: YYYY-MM-DD, 'today', 'yesterday'")

    # Search
    search_parser = sub.add_parser("search", help="Search notes by keyword")
    search_parser.add_argument("keyword", help="Keyword to search for")

    # Tags
    sub.add_parser("tags", help="List all tags used across notes")

    return parser


def main():
    parser = build_parser()

    # Handle the common case: `note "some text"` without the "add" subcommand
    # If first arg doesn't look like a subcommand, prepend "add"
    if len(sys.argv) > 1 and sys.argv[1] not in ("add", "list", "search", "tags", "--version", "-h", "--help"):
        sys.argv.insert(1, "add")

    args = parser.parse_args()
    config = load_config()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    commands = {
        "add": cmd_add,
        "list": cmd_list,
        "search": cmd_search,
        "tags": cmd_tags,
    }
    commands[args.command](args, config)


if __name__ == "__main__":
    main()
