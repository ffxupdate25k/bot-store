# Command name: /web_api   (called only by your Render server)
ADMIN = '7995243814'
try:
    req = options.json or {}
except:
    req = {}
saved = Bot.getData('web_secret')
if not saved or req.get('secret') != saved:
    Api.setWebhookResult({'bs': {'error': 'Secret mismatch. Run /web_link again and update Render.'}})
    raise ReturnCommand
uid = str(req.get('uid'))
a = str(req.get('a'))
p = req.get('p') or {}
cfg = Bot.getData('store_config') or {}
products = Bot.getData('store_products') or []
orders = Bot.getData('store_orders') or []
ideas = Bot.getData('store_ideas') or []
withdrawals = Bot.getData('store_withdrawals') or []
cur = User.getData('store_currency', user=uid) or 'NGN'
email = User.getData('telebot_email', user=uid) or ''
msg = ''
pay = None
val = str(p.get('v') or '').strip()
pid = str(p.get('id') or '')
item = None
for x in products:
    if str(x.get('id')) == pid:
        item = x
order = None
for o in orders:
    if o.get('ref') == p.get('ref') and o.get('user_id') == uid:
        order = o

if a == 'currency' and val in ['NGN', 'USD']:
    cur = val
    User.saveData('store_currency', cur, user=uid)
elif a == 'email':
    v = val.lower()
    if '@' in v and ' ' not in v and '.' in v.split('@')[-1]:
        email = v
        User.saveData('telebot_email', v, user=uid)
        msg = 'Email saved.'
    else:
        msg = 'That email is not valid.'
elif a == 'idea' and val:
    iid = str(Bot.genId())
    ideas.append({'id': iid, 'user_id': uid, 'idea': val[:1500], 'slides': [], 'status': 'pending'})
    Bot.saveData('store_ideas', ideas)
    bot.sendMessage('New idea ' + iid + ' from ' + uid + ':\n' + val[:1500], chat_id=int(ADMIN))
    msg = 'Your idea was sent to the admin.'
elif a == 'buy':
    amount = item.get('prices', {}).get(cur) if item and item.get('active') is True else None
    net = str(p.get('net') or '')
    oxa = cur == 'USD' and bool(cfg.get('oxapay_key'))
    key = cfg.get('oxapay_key') if oxa else cfg.get('paystack_secret')
    if amount is None:
        msg = 'This bot is not available in ' + cur + '.'
    elif not email:
        msg = 'Set your Telebot Creator email on the Me tab first.'
    elif not key:
        msg = 'Payments are not set up yet. Contact support.'
    elif oxa and net not in ['TRC20', 'BEP20', 'TON', 'Polygon', 'ERC20']:
        pay = {'networks': True, 'id': pid}
    else:
        ref = 'BOTSTORE-' + str(Bot.genId())
        order = {'ref': ref, 'user_id': uid, 'email': email, 'product_id': pid, 'product': item.get('name'), 'amount': amount, 'currency': cur, 'status': 'pending', 'created': str(time.time())}
        data = {}
        result = {}
        try:
            if oxa:
                result = HTTP.post('https://api.oxapay.com/v1/payment/white-label', headers={'merchant_api_key': key, 'Content-Type': 'application/json'}, json={'amount': float(amount), 'currency': 'USD', 'pay_currency': 'USDT', 'network': net, 'lifetime': 60, 'fee_paid_by_payer': 0, 'under_paid_coverage': 0, 'order_id': ref, 'email': email}).json()
            else:
                body = {'email': email, 'amount': str(int(round(float(amount) * 100))), 'currency': cur, 'reference': ref}
                url = 'https://api.paystack.co/transaction/initialize'
                if cur == 'NGN':
                    url = 'https://api.paystack.co/charge'
                    body['bank_transfer'] = {'account_expires_at': None}
                result = HTTP.post(url, headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'}, json=body).json()
            data = result.get('data') or {}
        except:
            result = {'message': 'The payment provider did not respond.'}
        if oxa and data.get('address') and data.get('track_id'):
            order.update({'provider': 'oxapay', 'track_id': str(data['track_id']), 'network': net})
            rows = [['Network', net], ['Amount (USDT)', str(data.get('pay_amount') or amount)], ['Address', str(data['address'])]]
            if data.get('memo'):
                rows.append(['Memo (required)', str(data['memo'])])
            pay = {'ref': ref, 'rows': rows, 'note': 'Send only USDT on this network, within 60 minutes. Cover your exchange fee so the full amount arrives.'}
        elif not oxa and cur == 'NGN' and data.get('account_number'):
            order['ref'] = str(data.get('reference') or ref)
            pay = {'ref': order['ref'], 'rows': [['Bank', str((data.get('bank') or {}).get('name'))], ['Account number', str(data['account_number'])], ['Account name', str(data.get('account_name'))], ['Amount (NGN)', str(amount)]], 'note': 'Send the exact amount within 30 minutes.'}
        elif not oxa and cur == 'USD' and data.get('authorization_url'):
            pay = {'ref': ref, 'rows': [['Amount (USD)', str(amount)]], 'url': data['authorization_url'], 'note': 'Pay by card, then tap Check payment.'}
        if pay:
            orders.append(order)
            Bot.saveData('store_orders', orders)
            User.saveData('watch_ref', order['ref'], user=uid)
            User.saveData('pending_paystack_ref', order['ref'], user=uid)
            Bot.runCommandAfter(10, '/auto_verify', options={'ref': order['ref'], 'n': 0})
        else:
            msg = 'Could not start payment: ' + str(data.get('message') or result.get('message') or result.get('error'))
elif a == 'verify' and order:
    if order.get('status') != 'pending':
        msg = 'Order status: ' + str(order.get('status'))
    else:
        paid = False
        try:
            if order.get('provider') == 'oxapay':
                d = HTTP.get('https://api.oxapay.com/v1/payment/' + str(order.get('track_id')), headers={'merchant_api_key': cfg.get('oxapay_key')}).json().get('data') or {}
                paid = str(d.get('status', '')).lower() == 'paid' and str(d.get('track_id')) == str(order.get('track_id'))
            else:
                r = HTTP.get('https://api.paystack.co/transaction/verify/' + order['ref'], headers={'Authorization': 'Bearer ' + cfg.get('paystack_secret', '')}).json()
                d = r.get('data') or {}
                paid = r.get('status') is True and d.get('status') == 'success' and d.get('currency') == order.get('currency') and int(d.get('amount', 0)) >= int(round(float(order['amount']) * 100))
        except:
            paid = False
        if paid:
            Bot.saveData('verified_payment_' + order['ref'], True)
            Bot.runCommandAfter(1, '/deliver_order', options=order['ref'])
            msg = 'Payment confirmed. Your bot is being sent.'
        else:
            msg = 'Payment not confirmed yet. Do not pay again.'
elif a == 'retry' and order:
    waiting = order.get('status') == 'awaiting_approval' and time.time() - float(order.get('sent_at') or 0) < 604800
    if waiting:
        msg = 'Already sent. Approve it on your Transfers page at telebotcreator.com.'
    elif order.get('status') in ['transfer_failed', 'transfer_failed_admin_review', 'awaiting_approval'] and Bot.getData('verified_payment_' + order['ref']):
        order['status'] = 'pending'
        order['email'] = email or order['email']
        Bot.saveData('store_orders', orders)
        Bot.runCommandAfter(1, '/deliver_order', options=order['ref'])
        msg = 'Sending again. Refresh in a moment.'
    else:
        msg = 'This order cannot be retried.'
elif a == 'withdraw' and p.get('cur') in ['NGN', 'USD']:
    c = p['cur']
    bal = float(User.getData('store_referral_earned_' + c, user=uid) or 0)
    low = float(cfg.get('minimum_' + c, 5000 if c == 'NGN' else 5))
    if not val:
        msg = 'Enter your payout details.'
    elif bal <= 0 or bal < low:
        msg = 'Balance ' + str(round(bal, 2)) + ' ' + c + '. Minimum is ' + str(low) + '.'
    else:
        User.saveData('store_referral_earned_' + c, 0, user=uid)
        wid = str(Bot.genId())
        withdrawals.append({'id': wid, 'user_id': uid, 'amount': bal, 'currency': c, 'details': val[:400], 'status': 'pending'})
        Bot.saveData('store_withdrawals', withdrawals)
        bot.sendMessage('Withdrawal ' + wid + '\nUser: ' + uid + '\nAmount: ' + str(bal) + ' ' + c + '\nDetails: ' + val[:400], chat_id=int(ADMIN))
        msg = 'Withdrawal submitted.'
elif a.startswith('adm_') and uid == ADMIN:
    msg = 'Saved.'
    if a == 'adm_add':
        try:
            ngn = float(p.get('ngn'))
            usd = float(p.get('usd'))
        except:
            ngn = 0
            usd = 0
        name = str(p.get('name') or '').strip()
        botid = str(p.get('bot_id') or '').strip()
        if not name or not botid or ngn <= 0 or usd <= 0:
            msg = 'Name, Bot ID and both prices are required.'
        else:
            token = str(p.get('token') or '').strip()
            feats = str(p.get('features') or '').strip()
            if not feats and token:
                try:
                    found = HTTP.get('https://api.telegram.org/bot' + token + '/getMyCommands').json().get('result') or []
                    feats = '\n'.join(['- ' + str(c.get('command')) + ': ' + str(c.get('description')) for c in found])
                except:
                    feats = ''
            products.append({'id': str(Bot.genId()), 'name': name[:60], 'bot_id': botid, 'bot_token': token, 'description': str(p.get('description') or ''), 'features': feats, 'image': str(p.get('image') or ''), 'demo_url': str(p.get('demo') or ''), 'prices': {'NGN': ngn, 'USD': usd}, 'active': True})
            Bot.saveData('store_products', products)
            msg = 'Bot listed and active.'
    elif a == 'adm_toggle' and item:
        item['active'] = not item.get('active')
        Bot.saveData('store_products', products)
    elif a == 'adm_price' and item:
        try:
            n = float(val)
        except:
            n = 0
        if n > 0 and p.get('cur') in ['NGN', 'USD']:
            item.setdefault('prices', {})[p['cur']] = n
            Bot.saveData('store_products', products)
        else:
            msg = 'Enter a number above 0.'
    elif a == 'adm_delete' and item:
        products.remove(item)
        Bot.saveData('store_products', products)
        msg = 'Deleted.'
    elif a == 'adm_approve':
        for w in withdrawals:
            if str(w.get('id')) == pid and w.get('status') == 'pending':
                w['status'] = 'approved_pending_manual_payout'
        Bot.saveData('store_withdrawals', withdrawals)
        msg = 'Approved. Now pay it manually.'
    elif a == 'adm_ready':
        for x in ideas:
            if str(x.get('id')) == pid and x.get('status') != 'available':
                try:
                    bot.sendMessage('Your bot idea is now available in the store:\n' + str(x.get('idea'))[:300], chat_id=int(x['user_id']))
                    x['status'] = 'available'
                    msg = 'User notified.'
                except:
                    msg = 'Could not message this user.'
        Bot.saveData('store_ideas', ideas)
    elif a == 'adm_broadcast' and val:
        Bot.broadcast(code='bot.sendMessage(' + jsondumps(val) + ')')
        msg = 'Broadcast submitted.'
    elif a == 'adm_set':
        k = str(p.get('k'))
        if k in ['paystack_secret', 'oxapay_key', 'gemini_key', 'support_contact'] and val:
            cfg[k] = val
        elif k in ['referral_percent', 'minimum_NGN', 'minimum_USD']:
            try:
                cfg[k] = float(val)
            except:
                msg = 'Enter a number.'
        else:
            msg = 'Enter a value.'
        Bot.saveData('store_config', cfg)
    elif a == 'adm_emoji':
        ids = Bot.getData('emoji_ids') or {}
        if not val:
            ids = {}
            msg = 'Emojis reset.'
        else:
            try:
                n = 0
                for s in bot.getStickerSet(val.rstrip('/').split('/')[-1]).stickers:
                    if s.custom_emoji_id and str(s.emoji) not in ids:
                        ids[str(s.emoji)] = str(s.custom_emoji_id)
                        n += 1
                msg = 'Added ' + str(n) + ' emojis.'
            except:
                msg = 'Could not read that pack.'
        Bot.saveData('emoji_ids', ids)

mine = [o for o in orders if o.get('user_id') == uid]
bots = []
for x in products:
    price = x.get('prices', {}).get(cur)
    if x.get('active') is True and price is not None:
        bots.append({'id': str(x.get('id')), 'n': str(x.get('name')), 'p': price, 'd': str(x.get('description') or '')[:300], 'f': str(x.get('features') or '')[:600], 'demo': x.get('demo_url') or '', 'img': x.get('image') or ''})
state = {'cur': cur, 'email': email, 'name': str(req.get('name') or ''), 'id': uid, 'bots': bots[-30:],
    'NGN': float(User.getData('store_referral_earned_NGN', user=uid) or 0), 'USD': float(User.getData('store_referral_earned_USD', user=uid) or 0),
    'orders': [{'r': o.get('ref'), 'n': o.get('product'), 'a': o.get('amount'), 'c': o.get('currency'), 's': o.get('status')} for o in mine[-10:]],
    'total': len(mine), 'done': len([o for o in mine if o.get('status') in ['delivered', 'awaiting_approval']]),
    'ref': 'https://t.me/' + bot.getMe().username + '?start=' + uid, 'support': str(cfg.get('support_contact') or ''), 'admin': uid == ADMIN}
if uid == ADMIN:
    state['adm'] = {
        'products': [{'id': str(x.get('id')), 'n': x.get('name'), 'on': bool(x.get('active')), 'prices': x.get('prices')} for x in products[-30:]],
        'orders': [{'n': o.get('product'), 'a': o.get('amount'), 'c': o.get('currency'), 's': o.get('status'), 'e': o.get('email')} for o in orders[-15:]],
        'ideas': [{'id': str(x.get('id')), 't': str(x.get('idea'))[:300], 's': x.get('status')} for x in ideas[-15:]],
        'withdrawals': [w for w in withdrawals if w.get('status') == 'pending'][:15],
        'stats': {'Products': len(products), 'Orders': len(orders), 'Pending orders': len([o for o in orders if o.get('status') == 'pending']), 'Ideas': len(ideas)},
        'set': {'referral_percent': cfg.get('referral_percent', 10), 'minimum_NGN': cfg.get('minimum_NGN', 5000), 'minimum_USD': cfg.get('minimum_USD', 5), 'support_contact': cfg.get('support_contact', ''),
            'paystack_secret': bool(cfg.get('paystack_secret')), 'oxapay_key': bool(cfg.get('oxapay_key')), 'gemini_key': bool(cfg.get('gemini_key'))}}
Api.setWebhookResult({'bs': {'state': state, 'msg': msg, 'pay': pay}})
