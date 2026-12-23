# Configuration
<!-- agent-hint
covers: each option of the command, which messages the bridge takes and what it posts
source: mattermost_bridge/__main__.py, mattermost_bridge/__init__.py, mattermost_bridge/mmost.py
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" docs/configuration.md | sort -u); do grep -qF -- "\"$f\"" mattermost_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: troubleshooting.md
-->

This page lists the options of `hivemind-mattermost-bridge` and tells you how a message moves through the bridge. `python -m mattermost_bridge` runs the same command.

## Example

```bash
hivemind-mattermost-bridge \
  --mail bot@example.com --pswd "<bot password>" --url chat.example.com \
  --tag @bot --tag @assistant \
  --key "<access key>" --password "<password>" --host 192.168.1.100 --port 5678 \
  --lang en-us
```

## Options

| Option | Default | Effect |
| :--- | :--- | :--- |
| `--mail` | required | Login of the bot account |
| `--pswd` | required | Password of the bot account |
| `--url` | required | [Address of the Mattermost server](account.md#the-server-address) |
| `--tag` | `@bot` | Text that triggers the bot in a channel. Repeat it for more tags |
| `--key` | identity file | HiveMind access key |
| `--password` | identity file | HiveMind password |
| `--host` | identity file | HiveMind server. The command adds `ws://` when the value has no `ws://` or `wss://` |
| `--port` | `5678` | HiveMind server port |
| `--self-signed` | off | Accept a self-signed certificate of the HiveMind server |
| `--lang` | `en-us` | Language of the utterances |

The identity file is `~/.config/hivemind/mattermost-bridge/_identity.json`. If it does not exist and the shared `~/.config/hivemind/_identity.json` exists, the bridge reads the shared file.

## Message flow

```mermaid
sequenceDiagram
    participant U as Mattermost user
    participant B as Bridge
    participant S as hivemind-core
    U->>B: post with a tag, or direct message
    B->>S: recognizer_loop:utterance (context channel, user)
    S->>B: speak (context channel, user)
    B->>U: @sender , reply
```

- In a channel, the bridge takes a post that contains a tag.
- In a direct message, the bridge takes each post. It needs no tag.
- The bridge removes each tag from the text.
- The bridge ignores the posts of its own account.
- The reply is `@`, the sender name, ` , ` and the text.
- The bridge sets the session id `mattermost-<channel id>` on the utterance.
- When a user joins a channel of the bot, the bot posts `hello @<user>`. When the bot account joins, it posts `Blip Blop, I am a Bot!`.
- On a `hive.complete_intent_failure` message, the bridge posts `I don't know how to answer that`. OpenVoiceOS does not send this type. When it has no match, it sends `ovos.intent.unmatched` or `complete_intent_failure`. The bridge handles neither type, so the bot posts nothing.

## Connection to Mattermost

- When the connection to Mattermost fails or ends, the bridge logs in again. It waits 1 second, then doubles the wait after each failure, up to 60 seconds. A successful connection sets the wait back to 1 second.
- After 60 seconds without an event, the bridge checks that its session is valid.
- A request to the REST API fails after 30 seconds without an answer.
- When Mattermost refuses the login, the command exits with code 77.

Do not restart the bridge on code 77, because Mattermost locks an account after repeated failures. In a systemd unit, set `RestartPreventExitStatus=77`.

## Python use

`start()` connects to the HiveMind server and starts the Mattermost listener in a thread. It raises an error when the handshake fails. By default it gives up after 10 retries, and the `handshake_max_retries` argument changes that number. Give `tags`, or the bridge takes no channel post.

```python
from mattermost_bridge import HiveMindMattermostBridge

bridge = HiveMindMattermostBridge(
    mail="bot@example.com", pswd="<bot password>", url="chat.example.com",
    tags=["@bot"], key="<access key>", password="<password>",
    host="ws://192.168.1.100", port=5678,
)
bridge.start()
bridge.listener.join()
```

`stop()` ends the listener and closes the HiveMind connection.

---
[← Server setup](setup.md) · [Home](index.md) · [Troubleshooting →](troubleshooting.md)
