#!/usr/bin/env python3
"""Send an EOS Commons email from the AgentMail inbox, dry-run by default.

Usage:
    python agentmail_send.py --template welcome --to someone@example.com
    python agentmail_send.py --template weekly --list --dry-run
    python agentmail_send.py --template weekly --list --confirm     # actually sends

Templates live in templates/*.txt with a {{name}} placeholder.
Nothing sends unless --confirm is passed. Free-tier accounts add a
"Sent via AgentMail" footer and start capped at 3 recipients in the first hour,
5 in the first day, 10 in the first week; --list refuses to exceed the cap.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.agentmail.to/v0"
INBOX = "eoscommunity@agentmail.to"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL_DIR = os.path.join(ROOT, "templates")
STORE = os.path.join(ROOT, "data", "subscribers.json")
ENV_PATHS = [r"C:\Users\monty\AppData\Local\hermes\.env", os.path.join(ROOT, ".env")]
FIRST_DAY_CAP = 5

SUBJECTS = {
    "welcome": "Welcome to EOS Commons",
    "weekly": "This Week at EOS Commons",
    "drop": "New from EOS Commons",
    "invite": "EOS Commons — an invitation",
}


def load_key():
    if os.environ.get("AGENTMAIL_API_KEY"):
        return os.environ["AGENTMAIL_API_KEY"]
    for path in ENV_PATHS:
        if os.path.exists(path):
            for line in open(path, encoding="utf-8", errors="replace"):
                if line.startswith("AGENTMAIL_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("AGENTMAIL_API_KEY not found")


def body_for(template, name="there"):
    path = os.path.join(TPL_DIR, f"{template}.txt")
    if not os.path.exists(path):
        sys.exit(f"template not found: {path}")
    text = open(path, encoding="utf-8").read()
    return re.sub(r"\{\{name\}\}", name, text)


def recipients(args):
    if args.to:
        return [args.to]
    if args.list:
        if not os.path.exists(STORE):
            sys.exit("no subscriber store yet; run agentmail_subscribers.py --harvest")
        return [s["email"] for s in json.load(open(STORE, encoding="utf-8"))["subscribers"]]
    sys.exit("pass --to ADDRESS or --list")


def send(key, to, subject, text):
    payload = json.dumps({"to": to, "subject": subject, "text": text}).encode()
    req = urllib.request.Request(
        f"{API}/inboxes/{urllib.parse.quote(INBOX)}/messages/send",
        data=payload,
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True, choices=sorted(SUBJECTS))
    ap.add_argument("--to")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--confirm", action="store_true")
    args = ap.parse_args()

    people = recipients(args)
    subject = SUBJECTS[args.template]
    print(f"template: {args.template} | subject: {subject}")
    print(f"recipients: {len(people)}")

    if args.list and len(people) > FIRST_DAY_CAP and args.confirm:
        sys.exit(f"refusing: {len(people)} recipients exceeds the first-day cap of {FIRST_DAY_CAP}. "
                 f"Send in capped batches and let the mailbox warm up.")

    key = load_key() if args.confirm else None
    for addr in people:
        text = body_for(args.template)
        if not args.confirm:
            print(f"  DRY RUN -> {addr} | {len(text)} chars | first line: {text.splitlines()[0][:60]}")
            continue
        status, resp = send(key, addr, subject, text)
        print(f"  {addr}: {status} {str(resp)[:120]}")

    if not args.confirm:
        print("\nnothing sent. add --confirm to send for real.")


if __name__ == "__main__":
    main()
