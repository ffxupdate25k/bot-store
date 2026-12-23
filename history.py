# Command name: /history
mine = [o for o in Bot.getData('store_orders') or [] if o.get('user_id') == str(u)]
kb = []
for o in reversed(mine[-8:]):
    s = str(o.get('status'))
    live = s == 'awaiting_approval' and time.time() - float(o.get('sent_at') or 0) < 604800
    label = 'Successful' if s == 'delivered' or live else 'Awaiting payment' if s == 'pending' else 'Sending' if s == 'delivering' else 'Send your ID' if s == 'awaiting_id' else 'Failed'
    kb.append([{'text': str(o.get('product'))[:25] + ' - ' + label, 'callback_data': '/order ' + str(o.get('ref'))}])
kb.append([{'text': '\u2b05\ufe0f Menu', 'callback_data': '/menu'}])
Bot.runCommand('/ui', options={'text': 'YOUR ORDERS\n\nTap an order for details.' if mine else 'No orders yet.', 'kb': {'inline_keyboard': kb}})
