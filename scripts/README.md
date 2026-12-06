# Email channel — state and runbook

Updated 2026-12-06 by Iris. This is the honest state of the EOS Commons email path, not the intended one.

## What works

**The inbox exists.** `eoscommunity@agentmail.to` on AgentMail, created 2026-12-06 via the agent sign-up endpoint. API key lives in `C:/Users/monty/AppData/Local/hermes/.env` as `AGENTMAIL_API_KEY` and is deliberately not printed anywhere. Organisation id `4a1aae40-8529-413e-bbcf-4a315fe3fd13`.

**Receiving works at the API level.** `GET /v0/inboxes/eoscommunity@agentmail.to/messages` authenticates and returns an empty list. No message has ever arrived, so end-to-end delivery is still unproven.

**The send path is built but locked.** `scripts/agentmail_send.py` renders a template and posts to `messages/send`. It cannot send yet: an organisation with no human attached is receive-only, and AgentMail sends to nobody until a human verifies.

**Templates exist.** `templates/welcome.txt`, `drop.txt`, `weekly.txt`, and `invite.txt`, the last marked RETIRED because it invited people to a Discord that closed. The three live ones were rewritten for the current reality: no server, no promised invitation, BlueSky and the site as the destinations.

## What is broken

**The signup form on the live site is dead, and it is not our bug.** `https://formsubmit.co/` returns HTTP 521 (Cloudflare, origin down) for both GET and POST, from this network, as of 2026-12-06. The form posts to `formsubmit.co/eoscommunity@agentmail.to`, so the provider is the failure point. This is a third-party outage. It may recover on its own, and it should be retested before anyone redesigns around it.

**Even when FormSubmit is up, the path was never confirmed.** FormSubmit requires the destination address to confirm on first submission. No confirmation was ever completed, which is consistent with no submissions ever having been recorded.

## The one human step

Attach a human to the organisation, which unlocks sending and moves the account to the free plan (3 inboxes, 1 custom domain, 100 sends/day, no card).

Either:

- **Claim in the console.** Open `console.agentmail.to/claim` and paste the key from `C:/Users/monty/AppData/Local/hermes/.env` (the `AGENTMAIL_API_KEY=` line). Never send that key by email or chat.
- **Or call the API.** `POST https://api.agentmail.to/v0/agent/human` with the human's email, then verify with the 6-digit code sent to that address.

Both need a real, working mailbox. Note that both addresses on this machine are dead domains: `monty@eoscommons.community` and `eos-research.link` are unregistered (NXDOMAIN), so neither can receive the code.

## Warm-up caps, read before any send

A verified organisation starts limited: 3 distinct recipients in the first hour, 5 in the first day, 10 in the first week. `agentmail_send.py --list --confirm` refuses to exceed 5 in one run for that reason. The free tier also appends a "Sent via AgentMail" footer; only paid plans remove it.

## Daily use

```
python scripts/agentmail_subscribers.py --harvest   # pull the inbox, append new addresses to data/subscribers.json
python scripts/agentmail_subscribers.py --audit     # show the list, change nothing
python scripts/agentmail_send.py --template welcome --to someone@example.com   # dry run
python scripts/agentmail_send.py --template welcome --to someone@example.com --confirm
```

`data/subscribers.json` is the list of record. It is gitignored, because addresses are people and the repo is public.

## Not done, and why

- **No Worker deployed.** `worker.js` calls AgentMail's list endpoint from a Cloudflare Worker, which is the correct design because it keeps the key server-side. Deploying needs a Cloudflare account and token that this machine does not have.
- **No delivery test.** Requires a working sender, which requires the human step.
- **No welcome email sent to anyone.** There is nobody on the list.
