# Server setup
<!-- agent-hint
covers: the steps from a new server to a running bridge
source: mattermost_bridge/__main__.py, mattermost_bridge/__init__.py
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" docs/setup.md | sort -u); do grep -qF -- "\"$f\"" mattermost_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: configuration.md
-->

This page takes you from a server with no clients to a running bridge.

> **Known defects: the bridge does not receive Mattermost messages.** The listener thread has no event loop ([issue 50](https://github.com/JarbasHiveMind/HiveMind_mattermost_bridge/issues/50)). The driver also makes a server-side TLS context for the event connection ([issue 54](https://github.com/JarbasHiveMind/HiveMind_mattermost_bridge/issues/54)). While these issues are open, no message reaches the server.

## Example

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

## Steps

1. Install [hivemind-core](https://github.com/JarbasHiveMind/HiveMind-core) on the server, then start it. Its documentation tells you how to select the agent that answers.

   ```bash
   uv pip install --prerelease=allow hivemind-core
   hivemind-core listen
   ```

2. Add the client with `add-client`, as in the example. A client can send only the message types that the server allows. The bridge sends one type, `recognizer_loop:utterance`.

   For a client that exists, give its node ID or its access key. `add-client` prints the node ID, and `hivemind-core list-clients` shows it. The server does not accept the client name here:

   ```bash
   hivemind-core allow-msg recognizer_loop:utterance "<node id>"
   ```

   If you give your own `--password` to `add-client`, make it long. The server refuses a password that is easy to guess.

3. Make the bot account. See [Mattermost account](account.md).

4. Install the bridge.

   ```bash
   uv pip install --prerelease=allow HiveMind-mattermost-bridge
   ```

5. Store the server credentials. Use the application name `mattermost-bridge`, which is the name that the bridge reads.

   ```bash
   hivemind-client --app mattermost-bridge set-identity \
     --key "<access key>" --password "<password>" --host ws://192.168.1.100
   ```

6. Start the bridge.

   ```bash
   hivemind-mattermost-bridge \
     --mail bot@example.com --pswd "<bot password>" \
     --url chat.example.com --tag @bot
   ```

   The bridge connects to port 5678. It does not read a port from the identity file. If your server uses a different port, give it with `--port`.

---
[← Mattermost account](account.md) · [Home](index.md) · [Configuration →](configuration.md)
