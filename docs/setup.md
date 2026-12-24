# Server setup
<!-- agent-hint
covers: the steps from the server to a running bridge, and the container image
source: mattermost_bridge/__main__.py, mattermost_bridge/__init__.py, Dockerfile, wait-for-creds.sh
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" docs/setup.md | sort -u); do grep -qF -- "\"$f\"" mattermost_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: configuration.md
-->

This page takes you from a server with no bridge client to a running bridge.

## Steps

1. Install [hivemind-core](https://github.com/JarbasHiveMind/HiveMind-core) on the server. It needs Python 3.11 or later.

   ```bash
   uv pip install --prerelease=allow hivemind-core
   ```

2. Select the agent that answers. By default the server gives each utterance to an OpenVoiceOS messagebus on `127.0.0.1:8181`. With no agent behind the server, the bot gets no answer. For a different agent, see [Install and run a server](https://github.com/JarbasHiveMind/HiveMind-core/blob/dev/docs/install-and-run.md).

3. Add a client for the bridge. The command prints the node ID, the access key and the password.

   ```bash
   hivemind-core add-client --name mattermost-bridge --allow recognizer_loop:utterance
   ```

   A client can send only the message types that the server allows. The bridge sends one type, `recognizer_loop:utterance`. For a client that exists, give its node ID or its access key. `hivemind-core list-clients` shows both. The command does not accept the client name:

   ```bash
   hivemind-core allow-msg recognizer_loop:utterance "<node id>"
   ```

   If you give your own `--password` to `add-client`, make it long. The server refuses a password that is easy to guess.

4. Start the server. It listens on port 5678 by default.

   ```bash
   hivemind-core listen
   ```

5. Make the bot account. See [Mattermost account](account.md).

6. On the bridge machine, install the bridge. It needs Python 3.10 or later.

   ```bash
   uv pip install --prerelease=allow HiveMind-mattermost-bridge
   ```

7. Store the server credentials. Use the application name `mattermost-bridge`, which is the name that the bridge reads.

   ```bash
   hivemind-client --app mattermost-bridge set-identity \
     --key "<access key>" --password "<password>" --host ws://192.168.1.100
   ```

8. Start the bridge.

   ```bash
   hivemind-mattermost-bridge \
     --mail bot@example.com --pswd "<bot password>" \
     --url chat.example.com --tag @bot
   ```

   The bridge connects to port 5678. It does not read a port from the identity file. If your server uses a different port, give it with `--port`.

9. Send a direct message to the bot, or write `@bot what time is it?` in one of its channels.

## Run in a container

The repository has a `Dockerfile`. The image installs the newest prerelease of the bridge from PyPI, not the files of your clone.

```bash
docker build -t hivemind-mattermost-bridge .
```

The container reads the credentials from `/creds/mattermost.env`. It waits 120 seconds for that file, and `CREDS_WAIT_TIMEOUT` changes the time. A shell reads the file, so put quotes around a value with spaces or shell characters.

```bash
MATTERMOST_EMAIL='bot@example.com'
MATTERMOST_PASSWORD='<bot password>'
HIVEMIND_ACCESS_KEY='<access key>'
HIVEMIND_PASSWORD='<password>'
```

Put that file in a `creds` folder, then start the container:

```bash
docker run -v "$PWD/creds:/creds" -v mattermost-identity:/root/.config/hivemind \
  -e HIVEMIND_HOST=ws://192.168.1.100 -e MATTERMOST_URL=chat.example.com \
  -e MATTERMOST_TAG=@bot \
  hivemind-mattermost-bridge
```

The volume on `/root/.config/hivemind` keeps the keys of the bridge. Without the volume, a replacement container has a different key, and the server then refuses it. `HIVEMIND_PORT` and `HIVEMIND_LANG` set the port and the language.

---
[← Mattermost account](account.md) · [Home](index.md) · [Configuration →](configuration.md)
