# Deckforge Runbook

How to get from `git clone` to first paying user. Written for a solo founder, no DevOps team.

## 1. Local dev (10 minutes)

```bash
# Install uv if you haven't: https://docs.astral.sh/uv/
uv sync
cp .env.example .env

# Generate a real SECRET_KEY
python -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(48))" >> .env

uv run deckforge
# → http://localhost:8000
```

Sign up with any email, paste an outline at /app/new, download a deck. The deterministic parser works without any API keys. That's enough to demo to friends and confirm the product is real.

## 2. Get an Anthropic key (5 minutes)

Sign up at console.anthropic.com, create an API key, paste into `.env` as `ANTHROPIC_API_KEY`. Restart. Pro users will now get Claude-written decks. Cost: roughly $0.05–$0.15 per generated deck depending on length, well under your $12/mo Pro price.

## 3. Stripe setup (30 minutes)

This is the only finicky part. Don't skip steps.

### Create the product and prices
1. dashboard.stripe.com → Products → Add product → name "Deckforge Pro"
2. Add two prices: $12 USD recurring monthly, $99 USD recurring yearly
3. Copy each `price_xxx` ID into `.env` as `STRIPE_PRICE_ID_PRO_MONTHLY` and `STRIPE_PRICE_ID_PRO_YEARLY`
4. Copy your secret key (Developers → API keys) to `STRIPE_SECRET_KEY`

### Webhook (so plan changes actually take effect)
1. Developers → Webhooks → Add endpoint → URL is `https://yourdomain.com/billing/webhook`
2. Select events: `checkout.session.completed`, `invoice.paid`, `invoice.payment_failed`, `customer.subscription.deleted`
3. Copy signing secret to `STRIPE_WEBHOOK_SECRET`

### Local webhook testing
```bash
# Once
brew install stripe/stripe-cli/stripe   # or see stripe.com/docs/stripe-cli
stripe login

# Forward webhooks to local
stripe listen --forward-to localhost:8000/billing/webhook
# Copy the whsec_xxx it prints into .env as STRIPE_WEBHOOK_SECRET
```

Trigger a test event:
```bash
stripe trigger checkout.session.completed
```

## 4. Deploy to a $7 VPS (45 minutes)

You don't need Docker, Kubernetes, or a managed platform. A single VPS handles thousands of users at this stage. Hetzner CX22 (~$5/mo) or DigitalOcean basic ($6/mo) is fine.

### Provision
- Ubuntu 24.04 LTS
- SSH in as root, create a non-root user, disable root login
- `apt update && apt install -y python3 python3-pip git curl ufw`
- `ufw allow 22 && ufw allow 80 && ufw allow 443 && ufw enable`

### Install uv on the server
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Clone and set up
```bash
cd /opt
git clone <your repo> deckforge
cd deckforge
uv sync
mkdir -p data storage
cp .env.example .env
# edit .env with production values, especially SECRET_KEY and BASE_URL
```

### Systemd service
Create `/etc/systemd/system/deckforge.service`:

```ini
[Unit]
Description=Deckforge
After=network.target

[Service]
Type=exec
User=deckforge
Group=deckforge
WorkingDirectory=/opt/deckforge
Environment=PATH=/home/deckforge/.local/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/home/deckforge/.local/bin/uv run uvicorn deckforge.app:app --host 127.0.0.1 --port 8000
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
useradd -r -m -s /bin/bash deckforge
chown -R deckforge:deckforge /opt/deckforge
# Re-install uv as the deckforge user
sudo -u deckforge bash -c 'curl -LsSf https://astral.sh/uv/install.sh | sh'
sudo -u deckforge bash -c 'cd /opt/deckforge && uv sync'

systemctl enable --now deckforge
systemctl status deckforge
```

### Caddy as reverse proxy (auto-HTTPS)
```bash
apt install -y caddy
```

`/etc/caddy/Caddyfile`:
```
yourdomain.com {
    reverse_proxy 127.0.0.1:8000
}
```

```bash
systemctl reload caddy
```

Point your domain's A record at the VPS, wait 60 seconds, visit `https://yourdomain.com`. Caddy provisions a Let's Encrypt cert automatically.

### Backups
SQLite + a daily snapshot is enough until you have real revenue. Add to crontab:

```bash
0 4 * * * sqlite3 /opt/deckforge/data/deckforge.db ".backup /var/backups/deckforge-$(date +\%F).db" && find /var/backups -name 'deckforge-*.db' -mtime +14 -delete
```

When you have paying customers, switch to Postgres + a managed backup. Don't do it before then.

## 5. The 30-day path to first dollar

This is more important than the deploy steps. Building it is one third of the job.

### Week 1 — confirm the product solves a real problem
- DM 20 people who've complained about making decks (Twitter, Reddit r/freelance, Indie Hackers). Show a 60-second screen recording. Ask if they'd use it.
- If 5+ say yes, keep going. If under 3, the problem isn't sharp enough — talk to more people before writing more code.

### Week 2 — public soft launch
- Buy a domain ($12/yr — `.app` or `.io` is fine), point at the VPS
- Post on r/SideProject, Indie Hackers, Hacker News (Show HN), and Product Hunt (Tuesday is best)
- Goal: 50 sign-ups, 10 active users
- Don't promote Pro yet. Watch what people make. Read every deck.

### Week 3 — fix the things you watched break
- Look at every deck a real user made. Note where output looks wrong. Fix template-by-template.
- Add the one missing archetype users keep asking for. (My guess: a process flow or a roadmap timeline.)
- Email every signup personally. "Hey, saw you made a deck — what would make you keep using this?"

### Week 4 — turn on Pro
- Email free users: "Pro is live, $12/mo for AI-written decks and watermark removal. First 50 customers get $9/mo for life."
- Lifetime grandfathered pricing is a real conversion lever for early users. Don't be precious.
- Goal: 5 paying customers. That's $60 MRR. It's not a business yet, but it's *real*.

After month 1, the work is product polish (more archetypes, better AI prompts, brand kit deep path) and distribution (SEO content, Reddit answers, integrations). Not infra.

## 6. What to monitor

Three things, and only three things, until you have $1k MRR:

1. **Daily signups** (raw count, sourced from where)
2. **Decks generated per user, week 1 vs week 4** (activation/retention proxy)
3. **Free → Pro conversion rate** (only meaningful after a few weeks of cohorts)

Don't add Mixpanel, PostHog, Datadog, etc. until one of these numbers tells you to. SQL queries against the `user` and `generationlog` tables answer all three.

## 7. When to break the architecture

You'll outgrow these in this order, with rough triggers:

- **SQLite → Postgres**: when you have 1k paid users or write contention shows up in logs.
- **In-process generation → background queue (RQ + Redis)**: when AI generation takes long enough that users see timeouts (>30s on a deck).
- **Single VPS → multi-server**: when you're saturating CPU on the box during Asia/EU peak.
- **No CDN → Cloudflare in front**: free; do this when you launch.

Premature scaling architecture is the second-most-common way solo SaaS dies, after never launching at all.
