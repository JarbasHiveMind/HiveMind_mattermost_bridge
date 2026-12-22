"""``MMostBot.listen`` in a thread, against a local Mattermost stand-in."""
import asyncio
import queue

import pytest
from mattermost_standin import LOGIN, PASSWORD, MattermostStandIn
from ovos_utils import create_daemon

from mattermost_bridge import mmost
from mattermost_bridge.mmost import MMostBot, MMostWebsocket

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
def received(server):
    """The messages that the listener thread hands to the bridge."""
    received = queue.Queue()
    bot = MMostBot(LOGIN, PASSWORD, "127.0.0.1", tags=["@bot"])
    server.attach(bot)
    bot.handle_direct_message = lambda *args: received.put(("direct", *args))
    bot.handle_mention = lambda *args: received.put(("mention", *args))
    create_daemon(bot.listen)
    assert server.listening.wait(20), "the listener did not open the websocket"
    yield received
    bot.driver.disconnect()


@pytest.mark.parametrize("sender, channel, name", [
    (ALICE, "dm-alice", "@alice"),
    (ZOE, "dm-zoe", "@zoe"),
])
def test_direct_message_from_any_user(server, received, sender, channel, name):
    server.post(sender, channel, "what time is it")
    assert received.get(timeout=20) == ("direct", "what time is it", name, channel)


def test_tag_is_removed_from_a_direct_message(server, received):
    server.post(ALICE, "dm-alice", "@bot what time is it")
    assert received.get(timeout=20) == ("direct", " what time is it", "@alice", "dm-alice")


def test_channel_post_needs_a_tag_and_own_posts_are_ignored(server, received):
    server.post(ALICE, "town", "good morning")
    server.post(BOT_ID, "dm-alice", "my own answer")
    server.post(ALICE, "town", "@bot what time is it")
    assert received.get(timeout=20) == ("mention", " what time is it", "@alice", "town")
    assert received.empty()


def test_listener_connects_again_after_a_lost_websocket(server, received):
    server.listening.clear()
    server._sockets[-1].close()
    assert server.listening.wait(20)
    server.post(ALICE, "dm-alice", "still there?")
    assert received.get(timeout=20) == ("direct", "still there?", "@alice", "dm-alice")


@pytest.mark.parametrize("trusted, host, reason", [
    (False, "127.0.0.1", "self-signed certificate"),
    (True, "localhost", "Hostname mismatch"),
])
def test_websocket_checks_certificate_and_host_name(server, monkeypatch,
                                                    trusted, host, reason):
    if not trusted:
        monkeypatch.delenv("SSL_CERT_FILE")
    bot = MMostBot(LOGIN, PASSWORD, "127.0.0.1")
    server.attach(bot)
    bot.driver.login()
    bot.driver.options["url"] = host
    websocket = MMostWebsocket(bot.driver.options, bot.driver.client.token)
    warnings = []

    def stop_at_first_warning(message):
        warnings.append(message)
        websocket.disconnect()

    monkeypatch.setattr(mmost.LOG, "warning", stop_at_first_warning)
    asyncio.run(asyncio.wait_for(websocket.connect(bot.event_handler), 20))
    assert "CERTIFICATE_VERIFY_FAILED" in warnings[0]
    assert reason in warnings[0]
    assert not server.listening.is_set()
