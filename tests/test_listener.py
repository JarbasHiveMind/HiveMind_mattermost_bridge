"""``MMostBot.listen`` in a thread, against a local Mattermost stand-in."""
import asyncio
import queue
import socket
import ssl
import threading
from types import SimpleNamespace

import pytest
from mattermost_standin import LOGIN, PASSWORD, MattermostStandIn

from mattermost_bridge import mmost
from mattermost_bridge.mmost import LoginRefused, MMostBot

BOT_ID = "m" * 26
ALICE = "a" * 26  # sorts before the bot
ZOE = "z" * 26  # sorts after the bot

# Mattermost names a direct channel with the two user ids in sorted order:
# GetDMNameFromIds in server/public/model/channel.go of mattermost/mattermost.
CHANNELS = {
    "dm-alice": {"type": "D", "name": f"{ALICE}__{BOT_ID}"},
    "dm-zoe": {"type": "D", "name": f"{BOT_ID}__{ZOE}"},
    "town": {"type": "O", "name": "town-square"},
}


@pytest.fixture
def server(tmp_path, monkeypatch):
    server = MattermostStandIn(
        tmp_path, monkeypatch,
        {BOT_ID: "bot", ALICE: "alice", ZOE: "zoe"}, CHANNELS)
    yield server
    server.close()


@pytest.fixture
def bot(server):
    bot = MMostBot(LOGIN, PASSWORD, "127.0.0.1", tags=["@bot"])
    server.attach(bot)
    yield bot
    bot.stop()


def _listen(bot):
    thread = threading.Thread(target=bot.listen, daemon=True)
    thread.start()
    return thread


def _replace_sleep(monkeypatch, sleep):
    """Replace ``asyncio.sleep`` in the bot only: websockets uses it too."""
    monkeypatch.setattr(mmost, "asyncio",
                        SimpleNamespace(**{**vars(asyncio), "sleep": sleep}))


@pytest.fixture
def received(server, bot):
    """The messages that the listener thread hands to the bridge."""
    received = queue.Queue()
    bot.handle_direct_message = lambda *args: received.put(("direct", *args))
    bot.handle_mention = lambda *args: received.put(("mention", *args))
    _listen(bot)
    assert server.listening.wait(20), "the listener did not open the websocket"
    return received


@pytest.mark.parametrize("sender, channel, name", [
    (ALICE, "dm-alice", "alice"),
    (ZOE, "dm-zoe", "zoe"),
])
def test_direct_message_from_any_user(server, received, sender, channel, name):
    server.post(sender, channel, "what time is it")
    assert received.get(timeout=20) == ("direct", "what time is it", name, channel)


def test_tag_is_removed_from_a_direct_message(server, received):
    server.post(ALICE, "dm-alice", "@bot what time is it")
    assert received.get(timeout=20) == ("direct", " what time is it", "alice", "dm-alice")


def test_channel_post_needs_a_tag_and_own_posts_are_ignored(server, received):
    server.post(ALICE, "town", "good morning")
    server.post(BOT_ID, "dm-alice", "my own answer")
    server.post(ALICE, "town", "@bot what time is it")
    assert received.get(timeout=20) == ("mention", " what time is it", "alice", "town")
    assert received.empty()


def test_listener_connects_again_after_a_lost_websocket(server, received):
    server.listening.clear()
    server._sockets[-1].close()
    assert server.listening.wait(20)
    server.post(ALICE, "dm-alice", "still there?")
    assert received.get(timeout=20) == ("direct", "still there?", "alice", "dm-alice")


@pytest.mark.parametrize("trusted, host, reason", [
    (False, "127.0.0.1", "self-signed certificate"),
    (True, "localhost", "Hostname mismatch"),
])
def test_websocket_checks_certificate_and_host_name(server, bot, monkeypatch,
                                                    trusted, host, reason):
    if not trusted:
        monkeypatch.delenv("SSL_CERT_FILE")
    bot.driver.login()
    bot.driver.options["url"] = host
    with pytest.raises(ssl.SSLCertVerificationError, match=reason):
        asyncio.run(asyncio.wait_for(bot._receive_events(), 20))
    assert not server.listening.is_set()


def test_a_login_without_an_answer_is_tried_again(server):
    bot = MMostBot(LOGIN, PASSWORD, "127.0.0.1", request_timeout=1)
    server.attach(bot)
    received = queue.Queue()
    bot.handle_direct_message = lambda *args: received.put(args)
    thread = _listen(bot)
    assert server.listening.wait(20)

    server.listening.clear()
    server.hold_logins = True
    server._sockets[-1].close()
    assert server.held.wait(20)
    server.hold_logins = False

    assert server.listening.wait(20), "the bot still waits for the first login"
    server.post(ALICE, "dm-alice", "still there?")
    assert received.get(timeout=20) == ("still there?", "alice", "dm-alice")
    bot.stop()
    thread.join(20)
    assert not thread.is_alive()


def test_requests_have_a_time_limit_by_default():
    bot = MMostBot(LOGIN, PASSWORD, "chat.example.com")
    assert bot.driver.client.request_timeout == 30


def test_an_ended_session_is_renewed(server, bot, received, monkeypatch):
    """The websocket stays open, so only the session check can find this."""
    monkeypatch.setattr(mmost, "SESSION_CHECK_INTERVAL", 0.2)
    server.post(ALICE, "dm-alice", "first")  # ends the wait with the old interval
    assert received.get(timeout=20)[1] == "first"
    server.end_session()
    assert server.listening.wait(20), "the bot did not log in again"
    assert server.logins == 2
    server.post(ALICE, "dm-alice", "still there?")
    assert received.get(timeout=20) == ("direct", "still there?", "alice", "dm-alice")


def test_a_valid_session_is_kept_on_a_quiet_server(server, received, monkeypatch):
    monkeypatch.setattr(mmost, "SESSION_CHECK_INTERVAL", 0.2)
    server.post(ALICE, "dm-alice", "first")
    received.get(timeout=20)
    server.session_checks = queue.Queue()
    assert [server.session_checks.get(timeout=20) for _ in range(3)] == [
        "Bearer stand-in-session-1"] * 3
    assert server.logins == 1


def test_a_refused_first_login_ends_the_listener(server, bot):
    server.password = "changed"
    with pytest.raises(LoginRefused, match="Mattermost refused the login: bad login"):
        bot.listen()
    assert (server.logins, server.refused) == (0, 1)
    assert bot.login_refused


def test_a_refused_later_login_ends_the_listener(server, bot):
    refused = queue.Queue()

    def listen():
        try:
            bot.listen()
        except LoginRefused as e:
            refused.put(str(e))

    threading.Thread(target=listen, daemon=True).start()
    assert server.listening.wait(20)
    server.password = "changed"
    server._sockets[-1].close()
    assert refused.get(timeout=20) == "Mattermost refused the login: bad login"
    assert (server.logins, server.refused) == (1, 1)


def test_an_unreachable_server_is_tried_again_with_a_growing_wait(monkeypatch):
    unused = socket.create_server(("127.0.0.1", 0))
    port = unused.getsockname()[1]
    unused.close()
    bot = MMostBot(LOGIN, PASSWORD, f"https://127.0.0.1:{port}")
    waits = []

    async def sleep(seconds):
        waits.append(seconds)
        if len(waits) == 8:
            bot._stopped = True

    _replace_sleep(monkeypatch, sleep)
    bot.listen()
    assert waits == [1, 2, 4, 8, 16, 32, 60, 60]


def test_the_wait_starts_again_after_a_connection(server, bot, monkeypatch):
    waits = queue.Queue()

    async def sleep(seconds):
        waits.put(seconds)

    _replace_sleep(monkeypatch, sleep)
    _listen(bot)
    for _ in range(3):
        assert server.listening.wait(20)
        server.listening.clear()
        server._sockets[-1].close()
        assert waits.get(timeout=20) == 1


def test_a_stopped_listener_does_not_answer_beside_a_new_one(server, bot, received):
    server.listening.clear()
    bot.stop()
    second = _listen(bot)
    assert server.listening.wait(20)
    for connection in server._sockets:
        server.post(ALICE, "dm-alice", "hello", connection)
    assert received.get(timeout=20)[1] == "hello"
    bot.stop()
    second.join(20)
    assert not second.is_alive()
    assert received.empty()


@pytest.mark.parametrize("url, rest, websocket", [
    ("chat.example.com", "https://chat.example.com:443/api/v4",
     "wss://chat.example.com:443/api/v4/websocket"),
    ("chat.example.com:8443", "https://chat.example.com:8443/api/v4",
     "wss://chat.example.com:8443/api/v4/websocket"),
    ("https://example.com/chat/", "https://example.com:443/chat/api/v4",
     "wss://example.com:443/chat/api/v4/websocket"),
    ("http://mattermost:8065", "http://mattermost:8065/api/v4",
     "ws://mattermost:8065/api/v4/websocket"),
    ("http://mattermost", "http://mattermost:80/api/v4",
     "ws://mattermost:80/api/v4/websocket"),
])
def test_the_url_sets_the_scheme_the_port_and_the_path(monkeypatch, url, rest, websocket):
    opened = []

    def connect(url, ssl):
        opened.append((url, ssl is not None))
        raise ConnectionError

    bot = MMostBot(LOGIN, PASSWORD, url)
    monkeypatch.setattr(mmost.websockets, "connect", connect)
    with pytest.raises(ConnectionError):
        asyncio.run(bot._receive_events())
    assert bot.driver.client.url == rest
    assert opened == [(websocket, websocket.startswith("wss"))]


@pytest.mark.parametrize("url", ["ftp://chat.example.com", "https://", ""])
def test_a_wrong_url_is_refused(url):
    with pytest.raises(ValueError, match="not a Mattermost server"):
        MMostBot(LOGIN, PASSWORD, url)
