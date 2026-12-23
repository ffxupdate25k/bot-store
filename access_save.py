# Command name: /access_save
if not User.getData('await') or str(msg or '').startswith('/'):
    User.saveData('await', False)
    raise ReturnCommand
User.saveData('await', False)
ref = User.getData('access_ref')
admin_id = str(msg or '').strip()
orders = Bot.getData('store_orders') or []
order = None
for o in orders:
    if o.get('ref') == ref and o.get('user_id') == str(u) and o.get('status') == 'awaiting_id':
        order = o
if not order:
    raise ReturnCommand
product = {}
for p in Bot.getData('store_products') or []:
    if str(p.get('id')) == str(order.get('product_id')):
        product = p
try:
    r = HTTP.post(product['grant_url'], headers={'x-store-key': product['grant_key'], 'Content-Type': 'application/json'}, json={'user': admin_id, 'order': ref}).json()
except:
    r = {'error': 'The app did not respond. Wait a minute and try again.'}
if r.get('ok') is True:
    order['status'] = 'delivered'
    Bot.saveData('store_orders', orders)
    referrer = User.getData('store_referrer')
    if referrer and not Bot.getData('commission_paid_' + ref):
        field = 'store_referral_earned_' + order['currency']
        percent = float((Bot.getData('store_config') or {}).get('referral_percent', 10))
        User.saveData(field, (User.getData(field, user=referrer) or 0) + float(order['amount']) * percent / 100, user=referrer)
        Bot.saveData('commission_paid_' + ref, True)
    Bot.runCommand('/ui', options={'text': 'You are now the admin. Close the app or website and open it again.', 'kb': {'inline_keyboard': [[{'text': 'Open it', 'url': product['link']}]]}})
    bot.sendMessage('Admin granted to ' + admin_id + '\nOrder: ' + ref, chat_id=7995243814)
else:
    Bot.runCommand('/ui', options={'text': 'Could not grant access: ' + str(r.get('error')), 'kb': {'inline_keyboard': [[{'text': 'Try again', 'callback_data': '/access ' + ref}]]}})
    bot.sendMessage('Grant failed for ' + ref + ': ' + str(r.get('error')), chat_id=7995243814)
