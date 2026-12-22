# HiveMind Mattermost Bridge documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o "([a-z0-9-]*\.md)" docs/index.md | tr -d "()" | sort -u)
see: ../readme.md
-->

With this bridge, the users of a Mattermost channel talk to a HiveMind server.

> **Known defects: the bridge does not receive Mattermost messages.** The listener thread has no event loop ([issue 50](https://github.com/JarbasHiveMind/HiveMind_mattermost_bridge/issues/50)). The driver also makes a server-side TLS context for the event connection ([issue 54](https://github.com/JarbasHiveMind/HiveMind_mattermost_bridge/issues/54)). While these issues are open, no message reaches the server.

## Quickstart

```bash
uv pip install --prerelease=allow HiveMind-mattermost-bridge
```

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

## Pages

| Page | What you get there |
| :--- | :--- |
| [Mattermost account](account.md) | The bot account, the server and who can reach it |
| [Server setup](setup.md) | The full path from the server to the first reply |
| [Configuration](configuration.md) | Options, identity file, message flow |
| [Troubleshooting](troubleshooting.md) | Errors and their repair |
