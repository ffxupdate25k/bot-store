# Command name: /retry_transfer
ref = str(params or '').strip()
orders = Bot.getData('store_orders') or []
order = None
for o in orders:
    if o.get('ref') == ref and o.get('user_id') == str(u):
        order = o
note = ''
if not order or not Bot.getData('verified_payment_' + ref):
    note = 'Order not found.'
elif order.get('status') == 'awaiting_approval' and time.time() - float(order.get('sent_at') or 0) < 604800:
    note = 'Your bot is already sent. Approve it on your Transfers page at telebotcreator.com.'
elif order.get('status') not in ['transfer_failed', 'transfer_failed_admin_review', 'awaiting_approval']:
    note = 'Order status: ' + str(order.get('status'))
if note:
    Bot.runCommand('/ui', options={'text': note})
    raise ReturnCommand
order['status'] = 'pending'
order['email'] = User.getData('telebot_email') or order['email']
Bot.saveData('store_orders', orders)
Bot.runCommand('/deliver_order', options=ref)
