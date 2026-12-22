# Command name: /confirm_buy
pid = str(params or '').strip()
email = User.getData('telebot_email') or 'not set yet'
text = 'BEFORE YOU PAY\n\nDo all three first, or the transfer will fail:\n1. Check your Telebot Creator email: ' + str(email) + '\n2. Turn on accepting bot transfers in your Telebot Creator account.\n3. Make sure no other bot is waiting for your approval.'
Bot.runCommand('/ui', options={'text': text, 'kb': {'inline_keyboard': [[{'text': 'Open Telebot Creator', 'url': 'https://telebotcreator.com/login'}], [{'text': '\u2705 I have done all three', 'callback_data': '/checkout ' + pid}], [{'text': 'Change email', 'callback_data': '/setemail'}], [{'text': '\u2b05\ufe0f Menu', 'callback_data': '/menu'}]]}})
