# millie-readwise

**English** | [한국어](README.ko.md)

An unofficial command-line tool that syncs your [Millie (밀리의서재)](https://www.millie.co.kr) e-book highlights to [Readwise](https://readwise.io).

📝 Read the story behind this project: [Moving 1,677 Millie highlights to Readwise (Korean)](https://sunforest3.tistory.com/15)

> [!WARNING]
> This project is not affiliated with, endorsed by, or supported by Millie (KT Millie Co., Ltd.) or Readwise, Inc. It relies on undocumented web APIs that may change without notice. Use it only with your own account and at your own risk.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [How It Works](#how-it-works)
- [Limitations](#limitations)
- [Disclaimer](#disclaimer)

## Overview

Millie lets you view highlights only one book at a time and provides no export feature. Readwise does not offer a native Millie integration either.

`millie-readwise` fills this gap. It retrieves every highlight from your Millie library and imports it into Readwise. Once your highlights are in Readwise, you can use its spaced-repetition review and its export integrations with Notion, Obsidian, and other note-taking tools.

## Features

- **Full library sync**: Imports highlights from every book in your Millie library.
- **Incremental updates**: Tracks synced highlights and sends only new ones on later runs.
- **Automatic authentication**: Signs in with your credentials and renews the session when it expires.
- **Rich metadata**: Includes book title, author, cover image, highlight note, timestamp, and a link back to the book on Millie.
- **Dry-run mode**: Previews what will be synced without sending anything to Readwise.

## Requirements

- [uv](https://docs.astral.sh/uv/) (Python 3.10 or later)
- A Millie account that signs in with an ID and password
  - Accounts that use social login (Kakao, Naver, Apple, Google) must first set a password in Millie's account settings.
- A Readwise account and an [access token](https://readwise.io/access_token)

## Installation

```bash
git clone https://github.com/sunforest30/millie-readwise.git
cd millie-readwise
uv sync
```

## Configuration

Create your configuration file from the template and restrict its permissions:

```bash
cp config.example.yml config.yml
chmod 600 config.yml
```

Then fill in `config.yml`:

```yaml
millie:
  username: ""   # Millie ID or phone number
  password: ""   # Millie password
readwise:
  token: ""      # Readwise access token
```

| Key | Description |
| --- | --- |
| `millie.username` | Your Millie ID or registered phone number |
| `millie.password` | Your Millie password |
| `readwise.token` | Access token from [readwise.io/access_token](https://readwise.io/access_token) |

> [!IMPORTANT]
> `config.yml` stores your Millie password in **plain text**. It is listed in `.gitignore`, but keep its permissions restricted with `chmod 600 config.yml` so that other users and programs on the same machine cannot read it. Never commit or share it.

## Usage

Preview the sync without sending anything to Readwise:

```bash
uv run millie-readwise --dry-run
```

Run the sync:

```bash
uv run millie-readwise
```

Example output:

```
Logged in to Millie.
팩트풀니스: 197 new
...
Done: 1677 new highlights from 35 books
```

The command is idempotent: running it again sends only highlights that have not been synced yet. To sync on a schedule, register the command with `cron` or macOS `launchd`.

## How It Works

1. **Authentication**: Signs in to Millie the same way the Millie website does. The session is cached in `.millie_session.json` and reused until it expires; the tool then signs in again automatically.
2. **Collection**: Retrieves the list of books that have highlights, then the highlights for each book. A short delay between requests keeps the load on Millie's servers low.
3. **Import**: Sends highlights to Readwise one book at a time through the [Readwise Highlights API](https://readwise.io/api_deets).
4. **State tracking**: Records synced highlight IDs in `.millie_synced.json`. Delete this file to re-sync everything from scratch.

Local files created at runtime:

| File | Purpose |
| --- | --- |
| `config.yml` | User credentials (not tracked by Git) |
| `.millie_session.json` | Cached Millie session (not tracked by Git) |
| `.millie_synced.json` | IDs of synced highlights (not tracked by Git) |

## Limitations

- Books with the same title and author are merged into a single book in Readwise.
- Highlights from the "종이책 문장" (paper book sentences) section are not synced.
- Highlights are hard to delete permanently in Readwise. Run `--dry-run` before your first sync.
- Changes to Millie's website may break the tool without notice.
- This tool uses Millie's undocumented internal APIs, not an official integration. It was built for personal backup of your own highlights. Review Millie's and Readwise's terms of service before use.

## Disclaimer

This is an independent, unofficial project for personal use. It accesses only the authenticated user's own highlights and does not download, store, or redistribute book content. Users are responsible for complying with Millie's and Readwise's terms of service. The author accepts no liability for any consequences of using this software.
