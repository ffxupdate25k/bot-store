# Command name: /web_link
if str(u) != '7995243814':
    raise ReturnCommand
secret = libs.Random.randomHex(48)
Bot.saveData('web_secret', secret)
cfg = Bot.getData('store_config') or {}
cfg['app_url'] = 'https://bot-store-u8sf.onrender.com/index.html'
Bot.saveData('store_config', cfg)
url = libs.Webhook.getUrlFor('/web_api', user_id=u)
bot.sendMessage('TBC_WEBHOOK_URL\n' + url)
bot.sendMessage('API_SECRET\n' + secret)
bot.sendMessage('Paste both into Render, then delete these two messages.')
