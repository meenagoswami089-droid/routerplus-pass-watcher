#!/usr/bin/env python3
"""Check RouterPlus Pass availability and send one ntfy alert per reopening."""
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from pathlib import Path
import json
import os
import re
import sys
from datetime import datetime, timezone

PASS_URL = "https://app.routerplus.com/pass"
STATE_FILE = Path(".watcher_state.json")
TIMEOUT = 25

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.buttons = []
        self._button_depth = 0
        self._button_text = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "button":
            self._button_depth += 1
            if self._button_depth == 1:
                self._button_text = []

    def handle_endtag(self, tag):
        if tag.lower() == "button" and self._button_depth:
            self._button_depth -= 1
            if self._button_depth == 0:
                label = " ".join(self._button_text).strip()
                if label:
                    self.buttons.append(label)

    def handle_data(self, data):
        cleaned = " ".join(data.split())
        if cleaned:
            self.parts.append(cleaned)
            if self._button_depth:
                self._button_text.append(cleaned)

def fetch_page():
    req = Request(PASS_URL, headers={
        "User-Agent": "RouterPlusPassWatcher/1.0 (availability monitor)",
        "Accept": "text/html,application/xhtml+xml",
    })
    with urlopen(req, timeout=TIMEOUT) as response:
        if response.status != 200:
            raise RuntimeError(f"RouterPlus returned HTTP {response.status}")
        raw = response.read()
        charset = response.headers.get_content_charset() or "utf-8"
    return raw.decode(charset, errors="replace")

def inspect_availability(html):
    parser = TextExtractor()
    parser.feed(html)
    text = re.sub(r"\s+", " ", " ".join(parser.parts)).strip()
    low = text.lower()

    # Locate the $5 plan card, ending before the $10 Pass Plus card.
    marker = re.search(r"routerplus pass\s*\$5\s*a month", low)
    if not marker:
        return False, "Could not confidently locate the $5 Pass card."

    start = marker.start()
    end_marker = low.find("routerplus pass plus", marker.end())
    card = low[start:end_marker] if end_marker != -1 else low[start:start + 1800]

    pause_phrases = (
        "new $5 and $10 passes are paused",
        "new passes are paused",
        "adding capacity",
    )
    if any(p in low for p in pause_phrases):
        return False, "The page still contains a capacity-pause notice."

    # Require a positive purchase label in the $5 card itself.
    active_labels = ("get pass", "buy pass", "subscribe", "purchase pass")
    if not any(label in card for label in active_labels):
        if "back soon" in card:
            return False, "The $5 card still says Back soon."
        return False, "No clear active purchase control was found in the $5 card."

    return True, "The $5 card appears to have an active purchase control and no pause notice."

def send_ntfy(topic, title, message, url):
    endpoint = f"https://ntfy.sh/{topic}"
    req = Request(
        endpoint,
        data=message.encode("utf-8"),
        headers={
            "Title": title,
            "Priority": "urgent",
            "Tags": "tada,white_check_mark",
            "Click": url,
            "Actions": f"view,Open RouterPlus Pass,{url}",
            "Content-Type": "text/plain; charset=utf-8",
        },
        method="POST",
    )
    with urlopen(req, timeout=TIMEOUT) as response:
        if response.status not in (200, 201):
            raise RuntimeError(f"ntfy returned HTTP {response.status}")

def read_state():
    if not STATE_FILE.exists():
        return {"alerted": False}
    try:
        return json.loads(STATE_FILE.read_text())
    except Exception:
        return {"alerted": False}

def write_state(state):
    STATE_FILE.write_text(json.dumps(state, indent=2) + "\n")

def main():
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        print("Missing NTFY_TOPIC environment variable.", file=sys.stderr)
        return 2

    try:
        html = fetch_page()
        available, reason = inspect_availability(html)
    except (URLError, HTTPError, TimeoutError, RuntimeError) as exc:
        print(f"Check failed (not treated as availability): {exc}", file=sys.stderr)
        return 1

    state = read_state()
    was_alerted = bool(state.get("alerted", False))
    print(f"available={available}: {reason}")

    if available and not was_alerted:
        send_ntfy(
            topic,
            "RouterPlus $5 Pass may be open!",
            "The $5 RouterPlus Pass appears to have an active purchase option. "
            "Open the official page and verify availability before proceeding.",
            PASS_URL,
        )
        write_state({"alerted": True})
        print("Availability alert sent.")
    elif not available and was_alerted:
        # Re-arm the watcher if the $5 plan closes again later.
        write_state({"alerted": False})
        print("Pass appears closed again; watcher re-armed.")
    elif was_alerted:
        print("Already alerted for this reopening; no duplicate notification.")
    else:
        print("Still unavailable; no notification sent.")

    return 0

if __name__ == "__main__":
    raise SystemExit(main())
