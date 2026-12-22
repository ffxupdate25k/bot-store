1. Render: replace index.html in your repo and redeploy.
2. Telebot Creator: replace /web_api, /history and /confirm_buy. Add the new /order command.
3. In /auto_verify, /deliver_order, /retry_transfer and /verify_payment:
   - change  The bot could not be sent yet.  to  Transfer failed.
   - in the line starting  kb = [[{'text': '... Retry sending'  change the text to 'View details'
     and '/retry_transfer ' to '/order '

Update 2: redeploy index.html and replace /web_api again.
