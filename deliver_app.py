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
        p['active'] = False
Bot.saveData('store_products', products)
order['status'] = 'awaiting_id'
Bot.saveData('store_orders', orders)
Bot.runCommand('/ui', options={'chat': int(order['user_id']), 'text': 'PAYMENT SUCCESSFUL\n\n1. Open the link and register.\n2. Come back and send your ' + ('website username' if kind == 'website' else 'Telegram ID: ' + str(order['user_id'])) + '\nOrder: ' + ref, 'kb': {'inline_keyboard': [[{'text': 'Open it', 'url': link}], [{'text': 'Send my details', 'callback_data': '/access ' + ref}]]}})
