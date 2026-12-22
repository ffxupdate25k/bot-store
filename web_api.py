# Command name: /app
# Must be an inline button: keyboard buttons give the app no login data
url = (Bot.getData('store_config') or {}).get('app_url') or 'https://bot-store-u8sf.onrender.com/index.html'
m = bot.sendMessage('Opening store...', reply_markup={'remove_keyboard': True})
bot.deleteMessage(chat_id=u, message_id=m.message_id)
bot.sendMessage('Tap below to open the store.', reply_markup={'inline_keyboard': [[{'text': 'Open Store', 'web_app': {'url': url}}]]})
