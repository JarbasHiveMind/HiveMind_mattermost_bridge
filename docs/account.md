# Mattermost account
<!-- agent-hint
covers: which account and server the bot needs and who can reach the server
source: mattermost_bridge/mmost.py
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" docs/account.md | sort -u); do grep -qF -- "\"$f\"" mattermost_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: setup.md
-->

The bridge logs in to Mattermost with a login and a password. This page tells you what the account and the server must have.

## The account

Make a user account for the bot, with an email address or a login and a password. The bridge does not log in with an access token, so a Mattermost bot account without a password does not work. Add the account to each channel where it must answer.

## The server

The bridge connects with `https` on port 443 and checks the certificate. You cannot change these values ([issue 52](https://github.com/JarbasHiveMind/HiveMind_mattermost_bridge/issues/52)). Give `--url` as the host name only, for example `chat.example.com`.

## Check the login

`MMostBot` runs without a HiveMind server. On the main thread it receives events, so this script tests the login:

```python
from mattermost_bridge.mmost import MMostBot

class EchoBot(MMostBot):
    def handle_direct_message(self, message, sender, channel_id):
        self.send_message(channel_id, message)

    def handle_mention(self, message, sender, channel_id):
        self.send_message(channel_id, message)

EchoBot("bot@example.com", "<bot password>", "chat.example.com", tags=["@bot"]).listen()
```

## Who can reach the server

Each user who can write to the bot can send utterances to your server. The command has no option to limit the users. Limit the channels of the bot account.

---
[Home](index.md) · [Server setup →](setup.md)
