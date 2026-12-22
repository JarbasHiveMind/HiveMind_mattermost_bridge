"""REAL HiveMind-side end-to-end test for the Mattermost bridge.

What this exercises (and what it does NOT)
------------------------------------------
This boots a **real hivemind-core hub** (hivescope's loopback topology — an
actual localhost WebSocket server) and drives the **real**
:class:`mattermost_bridge.HiveMindMattermostBridge` end to end over a real
:class:`~hivemind_bus_client.HiveMessageBusClient`. The full HiveMind code
path — handshake, encryption, BUS-message admission (whitelist-only ACL),
agent-bus injection, and reverse routing of the agent's ``speak`` back to the
originating satellite — is genuinely executed.

The Mattermost side is a local stand-in server (``tests/mattermost_standin.py``)
with the REST login and the event websocket over TLS. The real
``mattermostdriver`` logs in to it from the listener thread that
``bridge.start()`` makes. No real Mattermost server is used.

The proven round-trip::

    'posted' event on the Mattermost websocket
      -> MMostBot.event_handler -> on_mention or on_direct_message
      -> bridge.handle_mmost_message
      -> HiveMessageBusClient.emit(BUS recognizer_loop:utterance)   [real WS]
      -> hivemind-core admits + injects on the agent bus
      -> agent responder emits 'speak' routed back to this satellite
      -> bridge.on_mycroft('speak') -> bridge.handle_speak
      -> MMostBot.send_message -> POST /api/v4/posts on the stand-in
"""
import pytest
from mattermost_standin import LOGIN, PASSWORD, MattermostStandIn
from ovos_bus_client.message import Message

from json_database import JsonStorage

from hivemind_bus_client.client import HiveMessageBusClient
from hivemind_bus_client.identity import NodeIdentity
from hivescope.topology import TopologyBuilder


BOT_ID = "m" * 26
ALICE = "a" * 26
CHANNELS = {
    "chan-town": {"type": "O", "name": "town-square"},
    "chan-direct": {"type": "D", "name": f"{ALICE}__{BOT_ID}"},
}


def _extract_host_port(url: str):
    """Extract (host, port) from a loopback url like ws://127.0.0.1:PORT/."""
    parts = url.replace("ws://", "").replace("wss://", "").rstrip("/").split(":")
    return parts[0], int(parts[1])


def _make_hivemind_client(tmp_path, url: str, key: str, password: str,
                          name: str = "mattermost-bridge") -> HiveMessageBusClient:
    """A real HiveMessageBusClient pointed at the loopback hub.

    Mirrors the harness reference (_make_client in
    hivemind-test-harness/tests/test_hivemind_bus_client_e2e.py): a fully
    populated NodeIdentity so connect() has key/password/host/port without
    reading any on-disk identity file.
    """
    host, port = _extract_host_port(url)
    identity = NodeIdentity(identity_file=JsonStorage(str(tmp_path / f"{name}.json")))
    identity.access_key = key
    identity.password = password
    identity.default_master = f"ws://{host}"
    identity.default_port = port
    identity.name = name
    identity.site_id = "mattermost"
    return HiveMessageBusClient(
        key=key,
        password=password,
        host=f"ws://{host}",
        port=port,
        useragent=name,
        self_signed=False,
        identity=identity,
    )


def _install_agent_responder(master, answer: str = "the weather is sunny"):
    """Register a responder on the hub's agent bus.

    Pattern from hivemind-test-harness/tests/test_cascade.py
    (_setup_agent_responder): a handler on ``master.agent_protocol.bus`` reacts
    to ``recognizer_loop:utterance`` and emits ``speak``.

    The answer uses ``msg.reply``, as a skill does. It swaps ``source`` and
    ``destination``, so the speak goes to the peer that asked. A speak that keeps
    the peer in ``source`` is not delivered: the agent protocol reads it as a
    request of that peer. ``reply`` keeps the bridge's ``channel`` and ``user``
    context, which ``bridge.handle_speak`` needs.
    """
    bus = master.agent_protocol.bus

    def _responder(msg: Message):
        bus.emit(msg.reply("speak", {"utterance": answer}))

    bus.on("recognizer_loop:utterance", _responder)


@pytest.mark.parametrize("channel_id, text", [
    ("chan-town", "@bot what is the weather?"),
    ("chan-direct", "what is the weather?"),
])
def test_round_trip_mattermost_to_hivemind_and_back(tmp_path, monkeypatch,
                                                    channel_id, text):
    """Inbound Mattermost post -> real server -> agent speak -> Mattermost post."""
    from mattermost_bridge import HiveMindMattermostBridge
    from mattermost_bridge.mmost import MMostBot

    key = "mm-bridge-key"
    # poorman-handshake >=2.0.0a1 gates the symmetric handshake on password
    # entropy (>=40 bits); this must stay comfortably above that floor.
    password = "correct-horse-battery-staple-9f3a1c7e2b8d4055-mm"
    reply_text = "the weather is sunny"

    builder = TopologyBuilder()
    master = builder.add_master("M0", use_loopback=True)
    # hivemind-core is whitelist-only: grant exactly the type the bridge injects.
    master.register_satellite(
        key, password=password,
        allowed_types=["recognizer_loop:utterance"],
    )
    builder.start_all()
    standin = MattermostStandIn(tmp_path, monkeypatch,
                                {BOT_ID: "bot", ALICE: "alice"}, CHANNELS)
    bot = MMostBot(LOGIN, PASSWORD, "127.0.0.1", tags=["@bot"])
    standin.attach(bot)
    client = _make_hivemind_client(tmp_path, master.network_protocol.url,
                                   key, password)
    bridge = HiveMindMattermostBridge(bot=bot, client=client)
    utterances = []
    master.agent_protocol.bus.on(
        "recognizer_loop:utterance",
        lambda msg: utterances.append(msg.data["utterances"]))
    _install_agent_responder(master, answer=reply_text)
    try:
        bridge.start()
        assert standin.listening.wait(20), "the listener did not open the websocket"

        standin.post(ALICE, channel_id, text)

        assert standin.posted.wait(20), "no reply reached Mattermost"
        assert [[u.strip() for u in utt] for utt in utterances] == [["what is the weather?"]]
        (reply_channel, reply), = standin.posts
        assert reply_channel == channel_id
        assert "alice" in reply
        assert reply.endswith(reply_text)
        bot.driver.disconnect()
    finally:
        bridge.stop()
        standin.close()
        builder.stop_all()
