STORE BOT
1. Add new commands: /deliver_app, /access, /access_save.
2. Replace /history, /order, /web_api and redeploy the store index.html.
3. In /auto_verify, /verify_payment, /deliver_order and /retry_transfer, paste this ABOVE the line
   order['status'] = 'delivering'   (same indentation as that line):

if product and product.get('type') in ['miniapp', 'website']:
    Bot.runCommand('/deliver_app', options=ref)
    raise ReturnCommand

SPARE COPY OF XMAS FLEX (one per sale)
1. New bot, new database, new Render service from the updated code.
2. Set BOT_TOKEN, DATABASE_URL, ADMIN_IDS (yours) and GRANT_KEY (random, 24+ characters, no | or spaces).
3. In the store Mini App: Admin, Sell app or site, and paste the same GRANT_KEY.
