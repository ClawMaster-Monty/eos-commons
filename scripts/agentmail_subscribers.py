#!/usr/bin/env python3
"""Harvest mailing-list signups from the AgentMail inbox into subscribers.json.

Reads AGENTMAIL_API_KEY from C:/Users/monty/AppData/Local/hermes/.env (or the
environment). Never prints the key. Idempotent: running it twice adds nothing.

Usage:
    python agentmail_subscribers.py --audit     # show state, change nothing
    python agentmail_subscribers.py --harvest   # pull inbox, append new addresses
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API = "https://api.agentmail.to/v0"
INBOX = "eoscommunity@agentmail.to"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = os.path.join(ROOT, "data", "subscribers.json")
ENV_PATHS = [
    r"C:\Users\monty\AppData\Local\hermes\.env",
    os.path.join(ROOT, ".env"),
]
IGNORE = re.compile(
    r"(noreply|no-reply|donotreply|formsubmit|agentmail|example\.(com|org)|"
    r"@github\.com|@users\.noreply)", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def load_key():
    if os.environ.get("AGENTMAIL_API_KEY"):
        return os.environ["AGENTMAIL_API_KEY"]
    for path in ENV_PATHS:
        if not os.path.exists(path):
            continue
        for line in open(path, encoding="utf-8", errors="replace"):
            if line.startswith("AGENTMAIL_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("AGENTMAIL_API_KEY not found in environment or .env")


def api(path, key):
    req = urllib.request.Request(API + path, headers={"Authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"AgentMail {path} -> HTTP {e.code}: {e.read().decode()[:200]}")


def load_store():
    if os.path.exists(STORE):
        return json.load(open(STORE, encoding="utf-8"))
    return {"inbox": INBOX, "subscribers": [], "seen_message_ids": []}


def save_store(store):
    os.makedirs(os.path.dirname(STORE), exist_ok=True)
    json.dump(store, open(STORE, "w", encoding="utf-8"), indent=1)


def harvest(key, store):
    listing = api(f"/inboxes/{urllib.parse.quote(INBOX)}/messages?limit=100", key)
    messages = listing.get("messages", []) or []
    seen = set(store["seen_message_ids"])
    known = {s["email"].lower() for s in store["subscribers"]}
    added = 0
    for m in messages:
        mid = m.get("message_id") or m.get("id")
        if not mid or mid in seen:
            continue
        detail = api(f"/inboxes/{urllib.parse.quote(INBOX)}/messages/{mid}", key)
        text = " ".join(str(detail.get(k) or "") for k in ("extracted_text", "text", "html", "subject"))
        found = [e for e in EMAIL.findall(text) if not IGNORE.search(e)]
        for addr in found:
            if addr.lower() in known:
                continue
            store["subscribers"].append({
                "email": addr,
                "source": detail.get("subject") or "inbox",
                "first_seen": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "message_id": mid,
            })
            known.add(addr.lower())
            added += 1
        store["seen_message_ids"].append(mid)
    save_store(store)
    return len(messages), added


def audit(store):
    print(f"inbox:       {store['inbox']}")
    print(f"subscribers: {len(store['subscribers'])}")
    print(f"messages seen: {len(store['seen_message_ids'])}")
    for s in store["subscribers"][-10:]:
        print(f"  {s['email']:<40} {s['first_seen']}  {s['source'][:30]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--harvest", action="store_true")
    ap.add_argument("--audit", action="store_true")
    args = ap.parse_args()
    store = load_store()
    if args.harvest:
        key = load_key()
        total, added = harvest(key, store)
        print(f"scanned {total} message(s), added {added} new subscriber(s)")
    audit(store)


if __name__ == "__main__":
    main()
