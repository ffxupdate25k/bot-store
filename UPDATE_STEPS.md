1. Replace index.html in your store repo and redeploy.
2. Replace /web_api. Add (or replace) /deliver_app, /access, /access_save, /history and /order.
3. REQUIRED. In /auto_verify, /verify_payment, /deliver_order and /retry_transfer, paste above the line
   order['status'] = 'delivering'   (same indentation):

if product and product.get('type') in ['miniapp', 'website']:
    Bot.runCommand('/deliver_app', options=ref)
    raise ReturnCommand

4. In /checkout, paste directly above the line that starts  cur = User.getData :

if product and product.get('type') in ['miniapp', 'website']:
    Bot.runCommand('/ui', options={'text': 'Please buy this in the Mini App.'})
    raise ReturnCommand
