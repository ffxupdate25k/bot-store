# Set up and test
1. Deploy XmasFlex-with-store-access as a test copy. In ITS Render settings add BOT_TOKEN, DATABASE_URL, ADMIN_IDS and GRANT_KEY.
2. Store: replace index.html and srv.js in the repo, and replace /web_api in the bot.
3. Store admin panel > API key: save a key of 24+ characters.
4. Admin panel > Sell app or site: code xmas1, the test app's address and its GRANT_KEY.
   The listing is public, so test while your store has no buyers, or deactivate it under Products afterwards.
5. reqbin.com: POST https://YOUR-STORE.onrender.com/access/create
   Headers: x-api-key: your store API key, Content-Type: application/json
   Body: {"app":"xmas1","user":"SECOND_TELEGRAM_ID","order":"TEST-1"}
6. Expected "ok": true, and the admin panel appears for that account.
7. Before selling the copy, run in its database:
   DELETE FROM xf_admins WHERE id IN (SELECT user_id FROM xf_owner); DELETE FROM xf_owner;

Then follow MINIAPP_STEPS.md to switch on automatic delivery.
Websites need their own receiver that accepts a username. The Xmas Flex one accepts Telegram IDs only.
