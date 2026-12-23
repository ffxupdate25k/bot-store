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
# External call: POST /access/create on the store server
if req.get('a') == 'access':
    q = req.get('p') or {}
    saved_key = str((Bot.getData('store_config') or {}).get('store_api_key') or '')
    target = None
    for x in Bot.getData('store_products') or []:
        if x.get('grant_url') and str(q.get('app')) in [str(x.get('id')), str(x.get('code'))]:
            target = x
    if len(saved_key) < 24 or str(q.get('key')) != saved_key:
        out = {'ok': False, 'error': 'Wrong API key.'}
    elif not target:
        out = {'ok': False, 'error': 'Unknown app.'}
    else:
        try:
            out = HTTP.post(target['grant_url'], headers={'x-store-key': target['grant_key'], 'Content-Type': 'application/json'}, json={'user': str(q.get('user')), 'order': str(q.get('order'))}).json()
        except:
            out = {'ok': False, 'error': 'The app did not respond. Try again.'}
    Api.setWebhookResult({'bs': out})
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
found = None
listing = None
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
elif a in ['idea', 'idea_change'] and val:
    old = User.getData('idea_screens', user=uid) or []
    used = int(User.getData('idea_changes', user=uid) or 0)
    idea = val[:1500] if a == 'idea' else User.getData('idea_text', user=uid)
    if a == 'idea_change' and used >= 5:
        msg = 'Change limit reached. Send it or cancel.'
    elif idea:
        User.saveData('idea_text', idea, user=uid)
        User.saveData('idea_changes', 0 if a == 'idea' else used + 1, user=uid)
        screens = []
        prompt = 'You design Telegram bot screens. Reply ONLY in this plain format, 3 to 4 times, no markdown, no emojis:\nSCREEN: short title\nTEXT: the bot message in under 180 characters on one line\nBUTTONS: up to 5 short labels separated by |\n\nBot idea: ' + idea
        if a == 'idea_change':
            prompt += '\n\nPrevious design: ' + str(old) + '\nApply this change: ' + val[:600]
        try:
            model = cfg.get('gemini_model') or 'gemini-3.5-flash-lite'
            r = HTTP.post('https://generativelanguage.googleapis.com/v1beta/models/' + model + ':generateContent', headers={'x-goog-api-key': cfg.get('gemini_key'), 'Content-Type': 'application/json'}, json={'contents': [{'parts': [{'text': prompt}]}]}).json()
            for line in ''.join([str(z.get('text', '')) for z in r['candidates'][0]['content']['parts']]).split('\n'):
                tag = line.replace('*', '').strip().split(':', 1)
                if len(tag) != 2:
                    continue
                k = tag[0].strip().upper()
                v = tag[1].strip()
                if k == 'SCREEN' and len(screens) < 4:
                    screens.append({'title': v[:40], 'text': '', 'buttons': []})
                elif k == 'TEXT' and screens:
                    screens[-1]['text'] = v[:220]
                elif k == 'BUTTONS' and screens:
                    screens[-1]['buttons'] = [b.strip()[:24] for b in v.split('|') if b.strip()][:5]
        except:
            screens = []
        User.saveData('idea_screens', screens, user=uid)
        if not screens:
            msg = 'Preview not available. You can still send your idea.'
elif a == 'idea_cancel':
    User.saveData('idea_text', '', user=uid)
elif a == 'idea_confirm':
    idea = User.getData('idea_text', user=uid)
    if idea:
        iid = str(Bot.genId())
        ideas.append({'id': iid, 'user_id': uid, 'idea': idea, 'slides': User.getData('idea_screens', user=uid) or [], 'status': 'pending'})
        Bot.saveData('store_ideas', ideas)
        User.saveData('idea_text', '', user=uid)
        bot.sendMessage('New idea ' + iid + ' from ' + uid + ':\n' + idea, chat_id=int(ADMIN), reply_markup={'inline_keyboard': [[{'text': 'Open idea', 'callback_data': '/admin_idea ' + iid}]]})
        msg = 'Your idea was sent to the admin.'
elif a == 'search' and val:
    found = []
    live = [z for z in products if z.get('active') is True and z.get('prices', {}).get(cur) is not None][-30:]
    try:
        model = cfg.get('gemini_model') or 'gemini-3.5-flash-lite'
        prompt = 'A shopper wants: ' + val[:400] + '\nBots for sale:\n' + '\n'.join([str(i + 1) + ') ' + (str(z.get('name')) + ' ' + str(z.get('description')) + ' ' + str(z.get('features')))[:300] for i, z in enumerate(live)]) + '\nReply with only the numbers of up to 5 bots that fit, best first, separated by commas. Reply 0 if none fit.'
        r = HTTP.post('https://generativelanguage.googleapis.com/v1beta/models/' + model + ':generateContent', headers={'x-goog-api-key': cfg.get('gemini_key'), 'Content-Type': 'application/json'}, json={'contents': [{'parts': [{'text': prompt}]}]}).json()
        for n in re.findall(r'[0-9]+', str(r['candidates'][0]['content']['parts'][0]['text'])):
            if 0 < int(n) <= len(live):
                found.append(str(live[int(n) - 1].get('id')))
    except:
        found = None
        msg = 'Smart search is not available. Type to filter instead.'
elif a == 'buy':
    amount = item.get('prices', {}).get(cur) if item and item.get('active') is True else None
    net = str(p.get('net') or '')
    oxa = cur == 'USD' and bool(cfg.get('oxapay_key'))
    kind_of = item.get('type') if item else None
    who = str(p.get('who') or '').strip()
    block = ''
    if kind_of in ['miniapp', 'website']:
        busy = [o for o in orders if o.get('product_id') == pid and o.get('user_id') != uid and o.get('status') == 'pending' and time.time() - float(o.get('created') or 0) < (3900 if o.get('provider') == 'oxapay' else 2100)]
        if item.get('sold'):
            block = 'This product is sold out.'
        elif busy:
            block = 'Someone is paying for this now. Try again later.'
        elif kind_of == 'miniapp' and not (who.isdigit() and 5 <= len(who) <= 15):
            block = 'Enter a valid Telegram ID (numbers only).'
        elif kind_of == 'website' and (len(who) < 2 or len(who) > 50 or ' ' in who):
            block = 'Enter a valid username.'
    key = cfg.get('oxapay_key') if oxa else cfg.get('paystack_secret')
    if block:
        msg = block
    elif amount is None:
        msg = 'This bot is not available in ' + cur + '.'
    elif not email:
        msg = 'Add your email on the profile tab first.'
    elif not key:
        msg = 'Payments are not set up yet. Contact support.'
    elif oxa and net not in ['TRC20', 'BEP20', 'TON', 'Polygon', 'ERC20']:
        pay = {'networks': True, 'id': pid, 'who': who}
    else:
        ref = 'BOTSTORE-' + str(Bot.genId())
        order = {'ref': ref, 'user_id': uid, 'email': email, 'product_id': pid, 'product': item.get('name'), 'amount': amount, 'currency': cur, 'status': 'pending', 'created': str(time.time())}
        if kind_of in ['miniapp', 'website']:
            order['admin_to'] = who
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
            msg = 'Payment confirmed.'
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
    if a == 'adm_draft':
        names = [str(n)[:80] for n in (p.get('names') or []) if 'admin' not in str(n).lower()][:80]
        token = str(p.get('token') or '').strip()
        if not names and token:
            try:
                names = [str(c.get('command')) + ' - ' + str(c.get('description')) for c in HTTP.get('https://api.telegram.org/bot' + token + '/getMyCommands').json().get('result') or []]
            except:
                names = []
        typed = str(p.get('features') or '').strip()
        name = str(p.get('name') or 'this bot')
        if not names and not typed:
            msg = 'Add an export file, a bot token or some features first.'
        else:
            listing = {'description': 'Telegram bot: ' + name, 'features': '\n'.join(['- ' + n for n in names[:30]]) or typed}
            msg = 'Listing drafted. Review it, then tap List this bot.'
            try:
                model = cfg.get('gemini_model') or 'gemini-3.5-flash-lite'
                prompt = 'Write a sales listing for a Telegram bot named ' + name + '. Use only what is given and do not invent features. No emojis, no markdown. Format:\nDESCRIPTION: two sentences on one line\nFEATURES:\n- one short feature per line, at most 10\nGiven: ' + (', '.join(names) or typed[:1500])
                r = HTTP.post('https://generativelanguage.googleapis.com/v1beta/models/' + model + ':generateContent', headers={'x-goog-api-key': cfg.get('gemini_key'), 'Content-Type': 'application/json'}, json={'contents': [{'parts': [{'text': prompt}]}]}).json()
                head, tail = ''.join([str(z.get('text', '')) for z in r['candidates'][0]['content']['parts']]).replace('*', '').split('FEATURES:', 1)
                listing = {'description': head.replace('DESCRIPTION:', '').strip(), 'features': '\n'.join(['- ' + t.strip().lstrip('- ') for t in tail.split('\n') if t.strip()][:10])}
            except:
                msg = 'AI is not available, so a basic draft was made.'
    elif a == 'adm_slot':
        slot = str(p.get('slot') or '')
        try:
            n = int(p.get('n')) - 1
            s = bot.getStickerSet(str(p.get('pack')).strip().rstrip('/').split('/')[-1]).stickers[n]
            if n < 0 or not slot or not s.custom_emoji_id:
                raise ValueError()
            ids = Bot.getData('emoji_ids') or {}
            ids[slot] = str(s.custom_emoji_id)
            Bot.saveData('emoji_ids', ids)
            msg = 'Emoji saved.'
        except:
            msg = 'Check the pack link and the emoji number.'
    elif a == 'adm_addapp':
        f = {k: str(p.get(k) or '').strip() for k in ['name', 'code', 'type', 'link', 'url', 'key', 'ngn', 'usd', 'description']}
        try:
            ngn, usd = float(f['ngn']), float(f['usd'])
        except ValueError:
            ngn, usd = 0, 0
        if not f['name'] or not f['code'] or f['type'] not in ['miniapp', 'website'] or ngn <= 0 or usd <= 0:
            msg = 'Fill in the name, a short code, the type and both prices.'
        elif not f['link'].startswith('https://') or not f['url'].startswith('https://') or len(f['key']) < 24:
            msg = 'Links must start with https:// and the grant key needs 24 characters or more.'
        elif any(str(x.get('code')) == f['code'] for x in products):
            msg = 'That code is already used.'
        else:
            products.append({'id': str(Bot.genId()), 'code': f['code'], 'type': f['type'], 'name': f['name'][:60], 'prices': {'NGN': ngn, 'USD': usd}, 'link': f['link'], 'grant_url': f['url'].rstrip('/') + '/api/grant-admin', 'grant_key': f['key'], 'description': f['description'] or 'Comes with your own admin panel.', 'features': 'You become the admin after payment.', 'active': True})
            Bot.saveData('store_products', products)
            msg = 'App listed for sale.'
    elif a == 'adm_add':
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
                    link = None
                    for z in products:
                        if str(z.get('id')) == str(p.get('product')) and z.get('active') is True:
                            link = z
                    button = {'text': 'Buy Now', 'callback_data': '/confirm_buy ' + str(link.get('id'))} if link else {'text': 'Browse bots', 'callback_data': '/store_browse'}
                    text = 'Your idea was successfully created!\n\n' + str(x.get('idea'))[:300] + '\n\nIt is now available for purchase.'
                    if link:
                        text += '\nBot: ' + str(link.get('name'))
                    bot.sendMessage(text, chat_id=int(x['user_id']), reply_markup={'inline_keyboard': [[button]]})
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
        if k == 'store_api_key' and len(val) < 24:
            msg = 'Use 24 characters or more.'
        if (k == 'store_api_key' and len(val) >= 24) or k in ['paystack_secret', 'oxapay_key', 'gemini_key', 'support_contact'] and val:
            cfg[k] = val
        elif k in ['referral_percent', 'minimum_NGN', 'minimum_USD']:
            try:
                cfg[k] = float(val)
            except:
                msg = 'Enter a number.'
        elif k != 'store_api_key':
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
def kind(o):
    s = str(o.get('status'))
    if s == 'delivered' or (s == 'awaiting_approval' and time.time() - float(o.get('sent_at') or 0) < 604800):
        return 'ok'
    if s in ['transfer_failed', 'transfer_failed_admin_review', 'awaiting_approval']:
        return 'fail'
    if s == 'awaiting_id':
        return 'id'
    return 'pending' if s == 'pending' else 'sending'
paid = [o for o in mine if o.get('status') != 'pending']
bots = []
for x in products:
    price = x.get('prices', {}).get(cur)
    if x.get('active') is True and price is not None:
        bots.append({'id': str(x.get('id')), 'n': str(x.get('name')), 'p': price, 'd': str(x.get('description') or '')[:300], 'f': str(x.get('features') or '')[:600], 'demo': x.get('demo_url') or '', 'img': x.get('image') or '', 't': x.get('type') if x.get('type') in ['miniapp', 'website'] else 'bot', 'link': x.get('link') or '', 'sold': bool(x.get('sold')), 'mine': x.get('sold_to') == uid})
state = {'v': 9, 'cur': cur, 'email': email, 'name': str(req.get('name') or ''), 'id': uid, 'bots': bots[-30:],
    'NGN': float(User.getData('store_referral_earned_NGN', user=uid) or 0), 'USD': float(User.getData('store_referral_earned_USD', user=uid) or 0),
    'orders': [{'r': o.get('ref'), 'n': o.get('product'), 'a': o.get('amount'), 'c': o.get('currency'), 's': o.get('status'), 'k': kind(o), 'e': o.get('email'), 'to': o.get('admin_to') or '', 'why': str(o.get('transfer_result') or '')[:200] if o.get('admin_to') else '', 'link': next((z.get('link') for z in products if str(z.get('id')) == str(o.get('product_id')) and z.get('link')), '')} for o in mine[-10:]],
    'total': len(mine), 'done': len([o for o in mine if kind(o) == 'ok']),
    'draft': {'t': User.getData('idea_text', user=uid) or '', 's': User.getData('idea_screens', user=uid) or []},
    'spent': {c: sum([float(o.get('amount')) for o in paid if o.get('currency') == c]) for c in ['NGN', 'USD']}, 'last': str(paid[-1].get('product')) if paid else '',
    'ref': 'https://t.me/' + bot.getMe().username + '?start=' + uid, 'support': str(cfg.get('support_contact') or ''), 'admin': uid == ADMIN}
if uid == ADMIN:
    state['adm'] = {
        'products': [{'id': str(x.get('id')), 'n': str(x.get('name')) + (' (code: ' + str(x.get('code')) + ')' if x.get('code') else ''), 'on': bool(x.get('active')), 'prices': x.get('prices')} for x in products[-30:]],
        'orders': [{'n': o.get('product'), 'a': o.get('amount'), 'c': o.get('currency'), 's': o.get('status'), 'e': o.get('email')} for o in orders[-15:]],
        'ideas': [{'id': str(x.get('id')), 't': str(x.get('idea'))[:300], 's': x.get('status'), 'u': x.get('user_id'), 'sl': x.get('slides') or []} for x in ideas[-15:]],
        'withdrawals': [w for w in withdrawals if w.get('status') == 'pending'][:15],
        'stats': {'Products': len(products), 'Orders': len(orders), 'Pending orders': len([o for o in orders if o.get('status') == 'pending']), 'Ideas': len(ideas)},
        'set': {'referral_percent': cfg.get('referral_percent', 10), 'minimum_NGN': cfg.get('minimum_NGN', 5000), 'minimum_USD': cfg.get('minimum_USD', 5), 'support_contact': cfg.get('support_contact', ''),
            'paystack_secret': bool(cfg.get('paystack_secret')), 'oxapay_key': bool(cfg.get('oxapay_key')), 'gemini_key': bool(cfg.get('gemini_key')), 'store_api_key': bool(cfg.get('store_api_key'))}}
Api.setWebhookResult({'bs': {'state': state, 'msg': msg, 'pay': pay, 'found': found, 'listing': listing}})
