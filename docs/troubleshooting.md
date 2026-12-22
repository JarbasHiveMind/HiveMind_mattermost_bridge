# Troubleshooting
<!-- agent-hint
covers: the errors that the bridge and the server show, and their repair
source: mattermost_bridge/__init__.py, mattermost_bridge/mmost.py
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" docs/troubleshooting.md | sort -u); do grep -qF -- "\"$f\"" mattermost_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: configuration.md
-->

Each section starts with what you see.

## `HiveMind refused this identity: invalid api key`

The access key is wrong, or the server does not know it. Give the bridge the access key that `add-client` printed for it. `hivemind-core list-clients` on the server lists the registered clients.

## `There is no current event loop in thread`

The listener thread of the bridge stopped, and the bridge receives nothing ([issue 50](https://github.com/JarbasHiveMind/HiveMind_mattermost_bridge/issues/50)). The process continues to run.

## `Cannot create a client socket with a PROTOCOL_TLS_SERVER context`

The driver cannot open the event connection over TLS, and the bridge receives nothing ([issue 54](https://github.com/JarbasHiveMind/HiveMind_mattermost_bridge/issues/54)).

## The Mattermost login fails

Check that `--url` is a host name without `https://`, and that the login and password are correct. The server must use HTTPS on port 443.

## `NodeIdentity not set` or `host not set`

The bridge has no access key, password or host. Run `hivemind-client --app mattermost-bridge set-identity`, or give `--key`, `--password` and `--host`.

## The bot does not answer a direct message

Write a tag in the message ([issue 51](https://github.com/JarbasHiveMind/HiveMind_mattermost_bridge/issues/51)).

## The server receives no utterance

The server must allow `recognizer_loop:utterance` for the client. See [Server setup](setup.md).

## `Invalid Node ID!` from `allow-msg`

`allow-msg` and `reset-noise-pin` accept a node ID or an access key. They do not accept a client name. `hivemind-core list-clients` shows the node IDs.

## The server refuses the client key

The server records the key of a client on the first connection. A client with a new identity file has a new key. Remove the recorded key on the server, then start the bridge again. `hivemind-core list-clients` shows the node ID of the client:

```bash
hivemind-core reset-noise-pin "<node id>"
```

## The client refuses the server key

The client records the key of the server on the first connection. If you install the server again, remove the recorded key on the bridge machine:

```bash
hivemind-client --app mattermost-bridge forget-server
```

---
[← Configuration](configuration.md) · [Home](index.md)
