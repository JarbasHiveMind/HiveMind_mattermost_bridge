# Troubleshooting
<!-- agent-hint
covers: the errors that the bridge and the server show, and their repair
source: mattermost_bridge/__init__.py, mattermost_bridge/__main__.py, mattermost_bridge/mmost.py
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" docs/troubleshooting.md | sort -u); do grep -qF -- "\"$f\"" mattermost_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: configuration.md
-->

Each section starts with what you see.

## `NodeIdentity not set` or `host not set`

The bridge has no access key, password or host. Run `hivemind-client --app mattermost-bridge set-identity`, or give `--key`, `--password` and `--host`.

## `HiveMind refused this identity: invalid api key`

The access key is wrong, or the server does not know it. Give the bridge the access key that `add-client` printed for it. `hivemind-core list-clients` on the server lists the registered clients.

## `the password is wrong`

The password does not match the access key. Store the password that `add-client` printed.

## `timed out waiting for handshake`

The bridge did not complete the connection to the HiveMind server. Check that `hivemind-core listen` runs, and check `--host` and `--port`.

## `Mattermost refused the login`

Check `--mail` and `--pswd`. The command exits with code 77. Do not restart it before you correct the values, because Mattermost locks an account after repeated failures.

## `Mattermost connection lost`

The bridge cannot reach the Mattermost server, the connection ended, or the bridge failed to process an event. The line shows the cause, and the bridge logs in again.

- If the cause contains `Can not send messages before opening the websocket connection` or `HandshakeNotComplete`, the bridge did not send the message to the HiveMind server. That message is lost. Check that `hivemind-core listen` runs.
- For other causes, check `--url`. For a certificate error, see [the server address](account.md#the-server-address).

## `not a Mattermost server`

`--url` is not a host name, an `http` URL or an `https` URL.

## The bot does not answer

- In a channel, write a tag in the message. The default tag is `@bot`.
- Make sure that the bot account is a member of the team and of the channel.
- The server must allow `recognizer_loop:utterance` for the client. See [Server setup](setup.md).
- The server needs an agent that answers. See [Server setup](setup.md).

## `Invalid Node ID!` from `allow-msg`

`allow-msg` and `reset-noise-pin` accept a node ID or an access key. They do not accept a client name. `hivemind-core list-clients` shows the node IDs.

## `client Noise static key contradicts the pinned key`

The server records the key of a client on the first connection. A bridge on another machine, or with a deleted identity folder, has a different key. Remove the recorded key on the server, then start the bridge again:

```bash
hivemind-core reset-noise-pin "<node id>"
```

## `server Noise static key CHANGED`

The bridge records the key of the server on the first connection. If you install the server again, remove the recorded key on the bridge machine. Use the command that the error message shows. For example:

```bash
hivemind-client --app mattermost-bridge forget-server
```

If you give `--host` or `--port` to the bridge and they differ from the identity file, give the same values to `forget-server`.

---
[← Configuration](configuration.md) · [Home](index.md)
