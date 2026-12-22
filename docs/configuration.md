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
| `--url` | required | Host of the Mattermost server, without a scheme |
| `--tag` | `@bot` | Text that triggers the bot. Repeat it for more tags |
| `--key` | identity file | HiveMind access key |
| `--password` | identity file | HiveMind password |
| `--host` | identity file | Server host. The command adds `ws://` when the value has no scheme |
| `--port` | `5678` | Server port |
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
    B->>U: @@sender , reply
```

- The bridge takes a channel post that contains a tag, and removes the tag from the text.
- The bridge takes a direct message without a tag. This works only for some users ([issue 51](https://github.com/JarbasHiveMind/HiveMind_mattermost_bridge/issues/51)).
- The bridge ignores the posts of its own account.
- The reply is `@`, then the sender name, then ` , ` and the text. Mattermost sends the sender name with `@`, so the reply starts with `@@` ([issue 55](https://github.com/JarbasHiveMind/HiveMind_mattermost_bridge/issues/55)).
- The utterance has the session id `mattermost-<channel id>`.
- On `hive.complete_intent_failure`, the bridge posts `I don't know how to answer that`.
- When a user joins a channel of the bot, the bot posts `hello @<user>`.

## Python use

`start()` connects to the server and starts the listener in a thread. The connection fails after 10 handshake attempts. The `handshake_max_retries` argument changes that number.

```python
import time
from mattermost_bridge import HiveMindMattermostBridge

bridge = HiveMindMattermostBridge(
    mail="bot@example.com", pswd="<bot password>", url="chat.example.com",
    tags=["@bot"], key="<access key>", password="<password>",
    host="ws://192.168.1.100", port=5678,
)
bridge.start()
while True:
    time.sleep(1)
```

---
[← Server setup](setup.md) · [Home](index.md) · [Troubleshooting →](troubleshooting.md)
