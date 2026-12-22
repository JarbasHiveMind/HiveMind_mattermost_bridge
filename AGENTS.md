# AGENTS.md

`HiveMind_mattermost_bridge` is a HiveMind satellite whose input and output are a Mattermost account. It sends each message to `hivemind-core` as `recognizer_loop:utterance` and posts each `speak` in the same channel.

## Map

| Path | Content |
| :--- | :--- |
| `mattermost_bridge/__init__.py` | `HiveMindMattermostBridge`: connection and message flow |
| `mattermost_bridge/__main__.py` | `hivemind-mattermost-bridge` command |
| `mattermost_bridge/mmost.py` | `MMostBot`: `mattermostdriver` login and events |
| `tests/` | Unit tests; `tests/e2e/` runs a real `hivemind-core` in the test process |
| `examples/echobot.py` | Script that makes an `MMostBot`; it does not use its `EchoBot` class (issue 56) |
| `Dockerfile`, `wait-for-creds.sh` | Container image |
| `docs/index.md` | Reading order of the user docs |

## Setup and test

```bash
uv venv && uv pip install --python .venv/bin/python --prerelease=allow -e ".[test,e2e]"
.venv/bin/python -m pytest tests/ -q
```

## Rules

- `__init__` builds the client but does not connect it. `start()` connects once.
- `connect()` passes `handshake_max_retries`. Without a limit, a bad server blocks the call with no end.
- `MMostBot.listen` runs in a daemon thread. Test a change to it in a real thread, not only with a mock driver.
- The identity uses the application name `mattermost-bridge`.
- The server controls which message types the client can send. The bridge sends only `recognizer_loop:utterance`.
- Post the server answer with only the `@` and sender name prefix. The doubled `@` is issue 55.

## Pull requests

- Open a draft pull request against `dev`. Do not push to `dev` or `master`.
- Use conventional commits. Use `feat:` only for a change that a user can see.
- Keep floor pins only, with no lockfile. Do not add a GPL or AGPL dependency.
- Put an AI disclosure at the top of each pull request and issue that an agent writes.
- Do not edit `CHANGELOG.md` or `version.py`.
