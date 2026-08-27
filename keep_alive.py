import os
from threading import Thread
from flask import Flask

app = Flask("")


@app.route("/")
def home():
    return "Bot is online!"


def run():
    # Render provides the port in the PORT environment variable
    port = int(os.environ.get("PORT", 8080))
    # You MUST bind to 0.0.0.0, not localhost/127.0.0.1
    app.run(host="0.0.0.0", port=port)


def keep_alive():
    t = Thread(target=run)
    t.start()