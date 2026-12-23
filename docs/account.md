# Mattermost account
<!-- agent-hint
covers: which account the bot needs, how to give the server address and who can reach the bot
source: mattermost_bridge/mmost.py
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" docs/account.md | sort -u); do grep -qF -- "\"$f\"" mattermost_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: setup.md
-->

The bridge logs in to Mattermost with a login and a password. This page tells you what the account must have and how to give the server address.

## The account

Make a user account for the bot, with an email address or a login and a password. The bridge takes no access token, so a Mattermost bot account, which has no password, does not work. Add the account to the team, and to each channel where it must answer.

## The server address

`--url` takes a host name or a URL.

| `--url` value | Connection |
| :--- | :--- |
| `chat.example.com` | `https` on port 443 |
| `https://chat.example.com:8443` | `https` on port 8443 |
| `https://example.com/mattermost` | a Mattermost server below a path |
| `http://localhost:8065` | `http`, and the password is sent without encryption |

With `https`, the bridge checks the certificate and the host name. No option turns this check off. For a certificate from a private authority, set the environment variables `SSL_CERT_FILE` and `REQUESTS_CA_BUNDLE` to the certificate file of the authority.

## Check the login

This script tests the login only. It needs no HiveMind server.

```python
from mattermost_bridge.mmost import MMostBot

bot = MMostBot("bot@example.com", "<bot password>", "chat.example.com")
print(bot.driver.login()["username"])
```

To test the events too, set `url`, `mail` and `pswd` in [`examples/echobot.py`](../examples/echobot.py). Run it with the Python where you installed the bridge. It sends back each direct message, and each channel post that contains `@bot`.

## Who can reach the bot

Each user who can send a direct message to the account can send utterances to your server. The same is true for each user who can post in a channel of the account. The command has no option to limit the users. Limit in Mattermost who can reach the account.

---
[Home](index.md) · [Server setup →](setup.md)
