# HiveMind Mattermost Bridge
<!-- agent-hint
covers: what the bridge is, how to install it and one quickstart
source: mattermost_bridge/__main__.py, pyproject.toml
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" readme.md | sort -u); do grep -qF -- "\"$f\"" mattermost_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: docs/index.md
-->

This bridge connects a [Mattermost](https://mattermost.com) account to a [HiveMind](https://github.com/JarbasHiveMind/HiveMind-core) server (`hivemind-core`). A user mentions the bot in a channel. The bridge sends the text to the server, and posts the spoken reply in the same channel. The bridge is a HiveMind satellite.

> **Known defects: the bridge does not receive Mattermost messages.** The listener thread has no event loop ([issue 50](https://github.com/JarbasHiveMind/HiveMind_mattermost_bridge/issues/50)). The driver also makes a server-side TLS context for the event connection ([issue 54](https://github.com/JarbasHiveMind/HiveMind_mattermost_bridge/issues/54)). While these issues are open, no message reaches the server.

![The bridge logo](./mattermost.png)

## Requirements

- Python 3.10 or later.
- A `hivemind-core` server that the bridge can reach.
- A Mattermost server with HTTPS on port 443, and a user account for the bot. See [Mattermost account](docs/account.md).

## Install

```bash
uv pip install --prerelease=allow HiveMind-mattermost-bridge
```

## Quickstart

On the server, add a client for the bridge. The command makes the access key and the password:

```bash
hivemind-core add-client --name mattermost-bridge --allow recognizer_loop:utterance
```

```text
Database backend: SQLiteDB
Credentials added to database!

Node ID: 2
Admin Privileges: False
Friendly Name: mattermost-bridge
Access Key: 0f7e1bcf88cc769a7eb1ec8e51dda11d
Password: 5ee6ad21aceca403e6ba9f6fa6ad1086
Allowed Message Types: recognizer_loop:utterance
```

On the bridge machine, store the credentials and start the bridge:

```bash
hivemind-client --app mattermost-bridge set-identity \
  --key "<access key>" --password "<password>" --host ws://192.168.1.100
hivemind-mattermost-bridge \
  --mail bot@example.com --pswd "<bot password>" \
  --url chat.example.com --tag @bot
```

In a channel of the bot, write `@bot what time is it?`.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Index](docs/index.md) | The reading order |
| [Mattermost account](docs/account.md) | The bot account, the server and who can reach it |
| [Server setup](docs/setup.md) | The full path from the server to the first reply |
| [Configuration](docs/configuration.md) | Options, identity file, message flow |
| [Troubleshooting](docs/troubleshooting.md) | Errors and their repair |

## License

Apache 2.0. See [LICENSE](LICENSE).
