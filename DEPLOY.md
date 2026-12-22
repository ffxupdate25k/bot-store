# Bot Store — flat SRV route package

All files are at the ZIP root. There are no nested project folders.

## Telebot Creator commands
Import/paste these three Python command files as the matching commands:
- `web_api.py` → `/web_api`
- `web_link.py` → `/web_link`
- `app.py` → `/app`

Keep the other existing bot commands. Run `/web_link` once to obtain `TBC_WEBHOOK_URL` and `API_SECRET`.

## Render
Create a **Web Service** (not a Static Site) from the repository containing these root-level files.

- Build command: `npm install`
- Start command: `npm start`

Environment variables:
- `BOT_TOKEN` — newly generated Telegram bot token
- `TBC_WEBHOOK_URL` — value returned by `/web_link`
- `API_SECRET` — value returned by `/web_link`

The Node server is `srv.js`. It serves `index.html` at `/` and `/index.html`, and handles Mini App requests at `/api`.

## Important
Regenerate the bot token in BotFather if the token from any previous export was exposed. Keep the replacement token only in Telebot Creator / Render environment variables, never in `index.html`.
