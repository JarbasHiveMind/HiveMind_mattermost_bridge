# HiveMind Mattermost Bridge documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o "([a-z0-9-]*\.md)" docs/index.md | tr -d "()" | sort -u)
see: ../readme.md
-->

With this bridge, the users of a Mattermost server talk to a HiveMind server.

```mermaid
flowchart LR
    U[Mattermost user] <--> M[Mattermost server]
    M <--> B[hivemind-mattermost-bridge]
    B <--> S[hivemind-core]
    S <--> A[agent]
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

## Pages

| Page | What you get there |
| :--- | :--- |
| [Mattermost account](account.md) | The bot account, the server address and who can reach the bot |
| [Server setup](setup.md) | The full path from the server to the first reply, and the container |
| [Configuration](configuration.md) | Options, identity file, message flow |
| [Troubleshooting](troubleshooting.md) | Errors and their repair |
