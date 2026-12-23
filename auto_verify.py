# Command name: /auto_verify
if not options:
    raise ReturnCommand
ref = str(options.get('ref') or '')
n = int(options.get('n') or 0)
order = None
for o in Bot.getData('store_orders') or []:
    if o.get('ref') == ref:
        order = o
if not order or order.get('status') != 'pending':
    raise ReturnCommand
if User.getData('watch_ref', user=order['user_id']) != ref:
    raise ReturnCommand
cfg = Bot.getData('store_config') or {}
try:
    if order.get('provider') == 'oxapay':
        d = HTTP.get('https://api.oxapay.com/v1/payment/' + str(order.get('track_id')), headers={'merchant_api_key': cfg.get('oxapay_key')}).json().get('data') or {}
        paid = str(d.get('status', '')).lower() == 'paid' and str(d.get('track_id')) == str(order.get('track_id'))
    else:
        r = HTTP.get('https://api.paystack.co/transaction/verify/' + ref, headers={'Authorization': 'Bearer ' + str(cfg.get('paystack_secret'))}).json()
        d = r.get('data') or {}
        paid = r.get('status') is True and d.get('status') == 'success' and d.get('currency') == order.get('currency') and int(d.get('amount', 0)) >= int(round(float(order.get('amount')) * 100))
except:
    paid = False
oxa = order.get('provider') == 'oxapay'
if paid:
    Bot.saveData('verified_payment_' + ref, True)
    Bot.runCommand('/deliver_order', options=ref)
elif n < (450 if oxa else 600):
    Bot.runCommandAfter(10 if oxa else 3, '/auto_verify', options={'ref': ref, 'n': n + 1})
else:
    Bot.runCommand('/ui', options={'chat': int(order['user_id']), 'text': 'Stopped watching order ' + ref + '. If you already paid, tap Check.', 'kb': {'inline_keyboard': [[{'text': 'Check now', 'callback_data': '/verify_payment ' + ref}]]}})
