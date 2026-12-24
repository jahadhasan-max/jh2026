# Readiness app

A check, a booking page and an owner dashboard for AI Is The Business. The idea behind it: people already have the tools, and bolting them onto the old way of working does not get far. This shows one part of someone’s work rebuilt around AI.

- `#check`: ten questions, then one part of their work three ways (today, AI bolted on, AI native), steps from their weakest point, and instructions to copy. No email needed
- `#book`: open times in the visitor's own time zone, no double-booking, calendar file
- `#dashboard`: upcoming bookings, leads with their quiz answers, status, CSV export, opening hours

React 19 and [Astryx](https://github.com/meta/astryx) in front, one small Node server and SQLite behind. No server dependencies.

## Run it

Needs Node 22.13 or later.

```bash
npm ci --ignore-scripts
npm run build
OWNER_PASSWORD='at least 12 characters' INSECURE_COOKIE=1 npm start    # http://127.0.0.1:8787
```

| Setting | What it does |
|---|---|
| `OWNER_PASSWORD` | Required, 12 characters or more |
| `SESSION_SECRET` | Keeps you signed in across restarts. Any long random string |
| `DB_PATH` | Where bookings are stored. Default `readiness.db` |
| `HOST`, `PORT` | Default `127.0.0.1:8787` |
| `TRUST_PROXY=1` | Behind one reverse proxy, so rate limits see real visitors |
| `INSECURE_COOKIE=1` | Local testing without HTTPS only |

## Before real people use it

- Put it behind HTTPS and back up the database file.
- Publish a privacy notice: it stores names, emails, notes and quiz answers.
- Check the opening hours and time zone under Dashboard, Hours. The defaults are placeholders: weekdays 9 to 4, New York.
- It does not send email. Confirmations, reminders and cancellations are up to you for now.

## Where things are

`shared/` the check (`quiz.js`), what it teaches (`playbooks.js`, `native.js`), time slots and validation, used by both sides. `server/` the API. `src/` the screens.
`npm test` covers scoring for every combination of answers, clock changes, a ten-way race for one slot, and owner-only access.
`npm run build:page` makes a single-file copy that can run as a private Claude artifact.
