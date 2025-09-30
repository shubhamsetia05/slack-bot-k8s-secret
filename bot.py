import os
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

# Initialize the Slack app with tokens from environment variables
app = App(token=os.environ["SLACK_BOT_TOKEN"])
handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])

# Your bot logic here
@app.command("/your-command")
def handle_command(ack, say, command):
    ack()
    say("Hello! I'm your bot!")

if __name__ == "__main__":
    handler.start()
