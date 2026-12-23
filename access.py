# Command name: /access
User.saveData('access_ref', str(params or '').strip())
User.saveData('await', True)
Bot.runCommand('/ui', options={'text': 'Send the Telegram ID (Mini App) or username (website) that should be the admin.', 'kb': {'inline_keyboard': [[{'text': 'Cancel', 'callback_data': '/cancel menu'}]]}})
Bot.handleNextCommand('/access_save')
