"""Sync Millie (밀리의서재) highlights to Readwise.

Config: config.yml in the project root (see config.example.yml).
Usage:
  uv run millie-readwise            # sync new highlights
  uv run millie-readwise --dry-run  # print counts only
"""
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import yaml

MILLIE_API = "https://apis.millie.co.kr/v3/highlight/member"
MILLIE_LOGIN = "https://bff.millie.co.kr/web/auth/v2/login"
READWISE_API = "https://readwise.io/api/v2/highlights/"
ROOT = Path(__file__).resolve().parents[2]  # project root
STATE_FILE = ROOT / ".millie_synced.json"
SESSION_FILE = ROOT / ".millie_session.json"
CONFIG_FILE = ROOT / "config.yml"
KST = timezone(timedelta(hours=9))
PAGE_SIZE = 100


class MillieClient:
    """Millie API client that logs in with ID/PW and re-logs in when the session expires."""

    def __init__(self, username: str, password: str):
        self.username, self.password = username, password
        self.http = requests.Session()
        self.http.headers.update({
            "Accept": "application/json",
            "Origin": "https://www.millie.co.kr",
            "Referer": "https://www.millie.co.kr/",
        })
        self.member_seq = ""
        if SESSION_FILE.exists():
            cached = json.loads(SESSION_FILE.read_text())
            self._use_session(cached["session_id"], cached["member_seq"])
        else:
            self.login()

    def _use_session(self, session_id: str, member_seq: str) -> None:
        self.http.headers["session-id"] = session_id
        self.member_seq = member_seq

    def login(self) -> None:
        payload = {
            "loginType": 6 if self.username.isdigit() else 5,  # 5: ID, 6: phone
            "username": self.username,
            "password": self.password,
            "deviceOsType": "W",   # web
            "osVersion": "mac",
            "deviceType": 37,      # desktop web
        }
        res = self.http.post(MILLIE_LOGIN, json=payload, timeout=20)
        if not res.ok:
            sys.exit(f"Millie login failed ({res.status_code}): {res.text[:300]}")
        data = res.json()
        session_id, member_seq = data["sessionId"], str(data["memberSeq"])
        SESSION_FILE.write_text(json.dumps({"session_id": session_id, "member_seq": member_seq}))
        SESSION_FILE.chmod(0o600)
        self._use_session(session_id, member_seq)
        print("Logged in to Millie.")

    def get(self, path: str, **params) -> dict:
        res = self.http.get(f"{MILLIE_API}/{path}", params=params, timeout=20)
        if res.status_code in (401, 403):  # session expired: log in once and retry
            self.login()
            res = self.http.get(f"{MILLIE_API}/{path}", params=params, timeout=20)
        res.raise_for_status()
        time.sleep(0.3)  # be gentle with the unofficial API
        return res.json()

    def paginate(self, path: str, **params) -> list[dict]:
        items, page = [], 1
        while True:
            results = self.get(path, page=page, size=PAGE_SIZE, **params).get("results", [])
            items += results
            if len(results) < PAGE_SIZE:
                return items
            page += 1


def to_readwise(h: dict, book: dict, order: int) -> dict:
    created = datetime.strptime(h["created_at"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=KST)
    item = {
        "text": h["preview"][:8191],
        "title": book["content_name"],
        "author": book.get("author") or "",
        "category": "books",
        "source_type": "millie",
        "note": h.get("memo") or "",
        "location": order,
        "location_type": "order",
        "highlighted_at": created.isoformat(),
        "highlight_url": f"https://www.millie.co.kr/v4/book/{book['content_seq']}",
        "image_url": book.get("content_thumb_url"),
    }
    return {k: v for k, v in item.items() if v not in ("", None)}  # Readwise rejects blank fields


def load_config() -> dict:
    if not CONFIG_FILE.exists():
        sys.exit(f"{CONFIG_FILE.name} not found: copy config.example.yml and fill it in.")
    cfg = yaml.safe_load(CONFIG_FILE.read_text()) or {}
    millie, readwise = cfg.get("millie") or {}, cfg.get("readwise") or {}
    config = {
        "username": str(millie.get("username") or ""),
        "password": str(millie.get("password") or ""),
        "readwise_token": str(readwise.get("token") or ""),
    }
    missing = [k for k, v in config.items() if not v]
    if missing:
        sys.exit(f"Missing values in {CONFIG_FILE.name}: {', '.join(missing)}")
    return config


def main() -> None:
    dry_run = "--dry-run" in sys.argv
    config = load_config()
    millie = MillieClient(config["username"], config["password"])
    readwise_headers = {"Authorization": f"Token {config['readwise_token']}"}

    synced = set(json.loads(STATE_FILE.read_text())) if STATE_FILE.exists() else set()
    books = millie.paginate(f"books/{millie.member_seq}/", sort="-created_at")
    total_new = 0

    for entry in books:
        book = entry["content"]
        highlights = millie.paginate(f"detail/list/{book['content_seq']}/{millie.member_seq}/",
                                     color="all", sort="-updated_at")
        highlights.sort(key=lambda h: h["created_at"])
        payload = [to_readwise(h, book, i) for i, h in enumerate(highlights, 1)
                   if h["highlight_seq"] not in synced]
        if not payload:
            continue

        print(f"{book['content_name']}: {len(payload)} new")
        total_new += len(payload)
        if dry_run:
            continue

        res = requests.post(READWISE_API, headers=readwise_headers,
                            json={"highlights": payload}, timeout=30)
        if not res.ok:
            sys.exit(f"Readwise upload failed ({res.status_code}) for {book['content_name']}: {res.text[:1000]}")
        synced.update(h["highlight_seq"] for h in highlights)
        STATE_FILE.write_text(json.dumps(sorted(synced)))  # save per book so partial runs resume

    print(f"Done: {total_new} new highlights from {len(books)} books" + (" (dry run)" if dry_run else ""))


if __name__ == "__main__":
    main()
