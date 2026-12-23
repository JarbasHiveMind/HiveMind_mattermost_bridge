# AGENTS.md

`HiveMind_mattermost_bridge` is a HiveMind satellite whose input and output are a Mattermost account. It sends each direct message, and each channel post that contains a tag, to `hivemind-core` as `recognizer_loop:utterance`. It ignores its own posts. It posts each `speak` reply in the channel that the message context names.

## Map

| Path | Content |
| :--- | :--- |
| `mattermost_bridge/__init__.py` | `HiveMindMattermostBridge`: connection and message flow |
| `mattermost_bridge/__main__.py` | `hivemind-mattermost-bridge` command |
| `mattermost_bridge/mmost.py` | `MMostBot`: Mattermost login, events and reconnection |
| `tests/` | Unit tests. `tests/mattermost_standin.py` is a local Mattermost server with TLS |
| `tests/e2e/` | Round trip through a real `hivemind-core` in the test process |
| `examples/echobot.py` | Echo bot, an `EchoBot` subclass of `MMostBot` |
| `Dockerfile`, `wait-for-creds.sh` | Container image |
| `docs/index.md` | Reading order of the user docs |

## Setup and test

```bash
uv venv && uv pip install --python .venv/bin/python --prerelease=allow -e ".[test,e2e]"
.venv/bin/python -m pytest tests/ -q
```

## Rules

- `__init__` builds the client but does not connect it. `start()` connects once.
- The client constructor raises without an access key, a password and a host.
- `start()` passes `handshake_max_retries` to the `connect()` of the client. Without a limit, a bad server blocks the call with no end.
- `MMostBot.listen` runs in a daemon thread and owns its event loop. Test a change to it in a real thread against the stand-in server.
- A refused login ends the listener, and the command exits with code 77. Do not try the login again.
- The identity uses the application name `mattermost-bridge`.
- The server controls which message types the client can send. The bridge sends only `recognizer_loop:utterance`.
- `MMostBot` removes the `@` from `sender_name`, and `speak()` adds one.

## Pull requests

- Open a draft pull request against `dev`. Do not push to `dev` or `master`.
- Use conventional commits. Use `feat:` only for a change that a user can see.
- Keep floor pins only, with no lockfile. Do not add a GPL or AGPL dependency.
- Put an AI disclosure at the top of each pull request and issue that an agent writes.
- Do not edit `CHANGELOG.md` or `version.py`.
