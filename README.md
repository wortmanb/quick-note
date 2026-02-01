# quick-note 📝

A dead-simple CLI for appending timestamped notes to daily markdown files. No database, no cloud sync — just markdown files on disk.

Built for use with [Clawdbot](https://github.com/clawdbot/clawdbot) memory files, but works anywhere you want quick timestamped notes.

## Install

```bash
cd ~/git/quick-note
pip install -e .
```

Or just symlink it:

```bash
ln -sf ~/git/quick-note/quick_note.py ~/bin/note
chmod +x ~/git/quick-note/quick_note.py
```

## Usage

### Add notes

```bash
# Simple note (appends to today's file)
note "Had a great idea about the API redesign"

# With a tag
note -t todo "Buy milk"
note -t idea "Build a robot butler"
note -t decision "Use Python over JavaScript"

# Backdate
note -d yesterday "Forgot to write this down"
note -d 2026-01-15 "Backdated note"
```

### View notes

```bash
# Today's notes
note list

# Yesterday's
note list yesterday

# Specific date
note list 2026-01-15
```

### Search

```bash
# Search all note files
note search "API"
note search "robot"
```

### Tags

```bash
# See all tags used across all notes
note tags
```

## File Format

Notes are stored as markdown in daily files (`YYYY-MM-DD.md`):

```markdown
# Notes — 2026-02-01

- **09:15** — Had a great idea about the API redesign
- **09:20** [TODO] — Buy milk
- **14:30** [DECISION] — Use Python over JavaScript
```

Default location: `~/clawd/memory/` (same directory Clawdbot uses for daily memory files).

## Configuration

Create `~/.config/quick-note/config.toml` to override defaults:

```toml
notes_dir = "~/notes"        # Default: ~/clawd/memory
timezone = "US/Pacific"       # Default: America/New_York
```

## Requirements

- Python 3.11+ (uses `tomllib` from stdlib)
- No external dependencies

## License

MIT
