# Command name: /verify_payment
ref = str(params or '').strip() or User.getData('pending_paystack_ref') or ''
order = None
for o in Bot.getData('store_orders') or []:
    if o.get('ref') == ref and o.get('user_id') == str(u):
        order = o
back = [{'text': 'Menu', 'callback_data': '/menu'}]
if not order or order.get('status') != 'pending':
    Bot.runCommand('/ui', options={'text': 'Order not found.' if not order else 'Order status: ' + str(order.get('status')), 'kb': {'inline_keyboard': [back]}})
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
if paid:
    Bot.saveData('verified_payment_' + ref, True)
    Bot.runCommand('/deliver_order', options=ref)
else:
    Bot.runCommand('/ui', options={'text': 'Payment not confirmed yet. Do not pay again.', 'kb': {'inline_keyboard': [[{'text': 'Check again', 'callback_data': '/verify_payment ' + ref}], back]}})
