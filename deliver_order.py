# Command name: /deliver_order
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
product = None
for p in products:
    if str(p.get('id')) == str(order.get('product_id')):
        product = p
order['status'] = 'delivering'
Bot.saveData('store_orders', orders)
chat = int(order['user_id'])
menu = [{'text': '\u2b05\ufe0f Menu', 'callback_data': '/menu'}]
retry = [{'text': 'Retry', 'callback_data': '/retry_transfer ' + ref}]
is_app = bool(order.get('admin_to')) or bool(product and product.get('type') in ['miniapp', 'website'])
done = False
approval = False

if is_app:
    # Website or Mini App: call its API. No bot is transferred.
    link = str((product or {}).get('link') or '')
    who = order.get('admin_to')
    if product:
        product['sold'] = True
        product['sold_to'] = order['user_id']
        Bot.saveData('store_products', products)
    if not who:
        order['status'] = 'awaiting_id'
        text = 'PAYMENT SUCCESSFUL\n\nOpen the link and register, then send your Telegram ID or username.\nOrder: ' + ref
        kb = [[{'text': 'Send my details', 'callback_data': '/access ' + ref}], menu]
        if link:
            kb.insert(0, [{'text': 'Open it', 'url': link}])
    else:
        r = {'error': 'This listing was deleted. Contact support.'}
        if product and product.get('grant_url'):
            try:
                r = HTTP.post(product['grant_url'], headers={'x-store-key': product['grant_key'], 'Content-Type': 'application/json'}, json={'user': str(who), 'order': ref}).json()
            except:
                r = {'error': 'The app did not respond. Make sure it is deployed with the new code, then retry.'}
        done = r.get('ok') is True
        order['status'] = 'delivered' if done else 'transfer_failed'
        order['transfer_result'] = 'Admin granted' if done else str(r.get('error') or r)
        if done:
            text = 'PAYMENT SUCCESSFUL\n\n' + str(who) + ' is now an admin on ' + link + '\nOrder: ' + ref
            kb = [[{'text': 'Open it', 'url': link}], menu]
        else:
            text = 'Payment received, but admin access was not given yet.\n\nReason: ' + order['transfer_result'] + '\n\nDo not pay again.\nOrder: ' + ref
            kb = [retry, menu]
else:
    # Telegram bot: transfer it.
    result = {'message': 'This product is missing its Bot ID.'}
    if product and product.get('bot_id'):
        token = product.get('bot_token') or None
        try:
            result = Bot.Transfer(email=order['email'], bot_id=str(product['bot_id']), bot_token=token, run_now=bool(token))
        except:
            result = {'message': 'The transfer request could not be completed.'}
    status = ''
    reason = str(result)
    if isinstance(result, dict):
        status = str(result.get('status'))
        reason = str(result.get('message') or result)
    approval = status == 'approval_pending'
    done = approval or status in ['success', 'ok'] or (isinstance(result, dict) and result.get('ok') is True)
    order['status'] = 'awaiting_approval' if approval else 'delivered' if done else 'transfer_failed'
    order['transfer_result'] = str(result)
    if approval:
        text = 'PAYMENT SUCCESSFUL\n\nYour bot has been sent to ' + order['email'] + '.\n\nOne step left: log in at telebotcreator.com, open your Transfers page and tap Approve.\nOrder: ' + ref
        kb = [[{'text': 'Open Telebot Creator', 'url': 'https://telebotcreator.com/login'}], menu]
    elif done:
        text = 'PAYMENT SUCCESSFUL\n\nYour bot was transferred to ' + order['email'] + '.\nOrder: ' + ref
        kb = [menu]
    else:
        text = 'Payment received\nTransfer failed.\n\nReason: ' + reason + '\n\nTurn on accepting bots and clear any pending approval, then tap Retry. Do not pay again.\nOrder: ' + ref
        kb = [retry, [{'text': 'Change email', 'callback_data': '/setemail'}, {'text': 'Support', 'callback_data': '/support'}], menu]

order['sent_at'] = time.time()
Bot.saveData('store_orders', orders)
Bot.runCommand('/ui', options={'chat': chat, 'text': text, 'kb': {'inline_keyboard': kb}})
bot.sendMessage(str(order.get('product')) + '\nStatus: ' + order['status'] + '\nOrder: ' + ref + '\n' + str(order.get('transfer_result') or ''), chat_id=7995243814)
if done:
    referrer = User.getData('store_referrer', user=order['user_id'])
    if referrer and not Bot.getData('commission_paid_' + ref):
        percent = float((Bot.getData('store_config') or {}).get('referral_percent', 10))
        field = 'store_referral_earned_' + order['currency']
        User.saveData(field, (User.getData(field, user=referrer) or 0) + float(order['amount']) * percent / 100, user=referrer)
        Bot.saveData('commission_paid_' + ref, True)
