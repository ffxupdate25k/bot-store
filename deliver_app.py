# Command name: /deliver_app
ref = str(options or '')
if not ref or not Bot.getData('verified_payment_' + ref):
    raise ReturnCommand
orders = Bot.getData('store_orders') or []
order = None
for o in orders:
    if o.get('ref') == ref:
        order = o
if not order or order.get('status') != 'pending':
    raise ReturnCommand
products = Bot.getData('store_products') or []
link = ''
kind = 'miniapp'
for p in products:
    if str(p.get('id')) == str(order.get('product_id')):
        link = p.get('link')
        kind = p.get('type')
        p['sold'] = True
        p['sold_to'] = order['user_id']
Bot.saveData('store_products', products)
who = order.get('admin_to')
if who:
    product = {}
    for p in products:
        if str(p.get('id')) == str(order.get('product_id')):
            product = p
    order['status'] = 'delivering'
    Bot.saveData('store_orders', orders)
    try:
        r = HTTP.post(product['grant_url'], headers={'x-store-key': product['grant_key'], 'Content-Type': 'application/json'}, json={'user': who, 'order': ref}).json()
    except:
        r = {}
    if r.get('ok') is True:
        order['status'] = 'delivered'
        Bot.saveData('store_orders', orders)
        referrer = User.getData('store_referrer', user=order['user_id'])
        if referrer and not Bot.getData('commission_paid_' + ref):
            field = 'store_referral_earned_' + order['currency']
            percent = float((Bot.getData('store_config') or {}).get('referral_percent', 10))
            User.saveData(field, (User.getData(field, user=referrer) or 0) + float(order['amount']) * percent / 100, user=referrer)
            Bot.saveData('commission_paid_' + ref, True)
        Bot.runCommand('/ui', options={'chat': int(order['user_id']), 'text': 'PAYMENT SUCCESSFUL\n\n' + str(who) + ' is now an admin on ' + str(link) + '\nOrder: ' + ref, 'kb': {'inline_keyboard': [[{'text': 'Open it', 'url': link}]]}})
        bot.sendMessage('Sold: ' + str(order.get('product')) + '\nAdmin: ' + str(who), chat_id=7995243814)
        raise ReturnCommand
order['status'] = 'awaiting_id'
Bot.saveData('store_orders', orders)
Bot.runCommand('/ui', options={'chat': int(order['user_id']), 'text': 'PAYMENT SUCCESSFUL\n\n1. Open the link and register.\n2. Come back and send your ' + ('website username' if kind == 'website' else 'Telegram ID: ' + str(order['user_id'])) + '\nOrder: ' + ref, 'kb': {'inline_keyboard': [[{'text': 'Open it', 'url': link}], [{'text': 'Send my details', 'callback_data': '/access ' + ref}]]}})
