# HiveMind Mattermost Bridge
<!-- agent-hint
covers: what the bridge is, how to install it and one quickstart
source: mattermost_bridge/__main__.py, pyproject.toml
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" readme.md | sort -u); do grep -qF -- "\"$f\"" mattermost_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: docs/index.md
-->

This bridge connects a [Mattermost](https://mattermost.com) account to a [HiveMind](https://github.com/JarbasHiveMind/HiveMind-core) server (`hivemind-core`). A user sends a direct message to the account, or writes a tag such as `@bot` in a channel. The bridge sends the text to the server and posts the spoken reply in the same channel. The bridge is a HiveMind satellite.

![The bridge logo](./mattermost.png)

## Requirements

- Python 3.10 or later for the bridge.
- A `hivemind-core` server that the bridge can reach, with an agent behind it.
- A Mattermost server, and a user account for the bot. See [Mattermost account](docs/account.md).

## Install

```bash
uv pip install --prerelease=allow HiveMind-mattermost-bridge
```

## Quickstart

On the server, install `hivemind-core`, add a client for the bridge and start the server. `add-client` prints the access key and the password. `--allow` lets the client send the one message type that the bridge sends.

```bash
uv pip install --prerelease=allow hivemind-core
hivemind-core add-client --name mattermost-bridge --allow recognizer_loop:utterance
hivemind-core listen
```

The server needs an agent that answers. By default it gives each utterance to an OpenVoiceOS messagebus on `127.0.0.1:8181`. With no agent behind the server, the bot gets no answer.

On the bridge machine, install the bridge, store the credentials and start it:

```bash
uv pip install --prerelease=allow HiveMind-mattermost-bridge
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
| [Mattermost account](docs/account.md) | The bot account, the server address and who can reach the bot |
| [Server setup](docs/setup.md) | The full path from the server to the first reply, and the container |
| [Configuration](docs/configuration.md) | Options, identity file, message flow |
| [Troubleshooting](docs/troubleshooting.md) | Errors and their repair |
| [HiveMind community docs](https://jarbashivemind.github.io/HiveMind-community-docs/integrations/mattermost/) | The page of this bridge in the HiveMind documentation |

## License

Apache 2.0. See [LICENSE](LICENSE).
