# Command name: /order   (new)
ref = str(params or '').strip()
order = None
for o in Bot.getData('store_orders') or []:
    if o.get('ref') == ref and o.get('user_id') == str(u):
        order = o
if not order:
    raise ReturnCommand
s = str(order.get('status'))
live = s == 'awaiting_approval' and time.time() - float(order.get('sent_at') or 0) < 604800
kb = []
if s == 'delivered' or live:
    state = 'Successful' + ('\nApprove it on your Transfers page at telebotcreator.com.' if live else '')
elif s == 'pending':
    state = 'Awaiting payment'
    kb.append([{'text': 'Check payment', 'callback_data': '/verify_payment ' + ref}])
elif s == 'awaiting_id':
    state = 'Paid. Send your Telegram ID.'
    kb.append([{'text': 'Send my ID', 'callback_data': '/access ' + ref}])
elif s == 'delivering':
    state = 'Sending'
else:
    state = 'Failed\nTurn on accepting bots and clear any pending approval, then retry. Do not pay again.'
    kb.append([{'text': 'Retry transfer', 'callback_data': '/retry_transfer ' + ref}])
kb.append([{'text': '\u2b05\ufe0f Orders', 'callback_data': '/history'}])
Bot.runCommand('/ui', options={'text': str(order.get('product')) + '\n' + str(order.get('amount')) + ' ' + str(order.get('currency')) + '\nOrder: ' + ref + '\nSent to: ' + str(order.get('email')) + '\n\nStatus: ' + state, 'kb': {'inline_keyboard': kb}})
