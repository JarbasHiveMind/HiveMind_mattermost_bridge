"""A local stand-in for the parts of a Mattermost server that the bot uses.

It serves the REST login, user, channel and post endpoints and the event
websocket, all with TLS. The REST and websocket sides listen on two ports.
"""
import datetime
import ipaddress
import json
import queue
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from mattermostdriver import Driver
from websockets.exceptions import ConnectionClosed
from websockets.sync.server import serve

LOGIN = "bot@example.com"
PASSWORD = "not-a-real-password"


def _write_certificate(path):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "stand-in")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder()
            .subject_name(name).issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=1))
            .add_extension(x509.SubjectAlternativeName(
                [x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), False)
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), True)
            .sign(key, hashes.SHA256()))
    path.write_bytes(
        cert.public_bytes(serialization.Encoding.PEM) +
        key.private_bytes(serialization.Encoding.PEM,
                          serialization.PrivateFormat.PKCS8,
                          serialization.NoEncryption()))


class MattermostStandIn:
    def __init__(self, tmp_path, monkeypatch, users, channels):
        """``users`` maps id to username (the first is the bot).
        ``channels`` maps id to the ``name`` and ``type`` of the channel."""
        self.users = users
        self.bot_id = next(iter(users))
        self.channels = channels
        self.posts = []
        self.posted = threading.Event()
        self.listening = threading.Event()
        self.password = PASSWORD
        self.logins = 0
        self.refused = 0
        self.session = None
        self.session_checks = queue.Queue()
        self.hold_logins = False
        self.held = threading.Event()
        self._closed = threading.Event()
        self._sockets = []

        pem = tmp_path / "stand-in.pem"
        _write_certificate(pem)
        monkeypatch.setenv("SSL_CERT_FILE", str(pem))
        monkeypatch.setenv("REQUESTS_CA_BUNDLE", str(pem))
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(pem)

        self._rest = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self._rest.socket = context.wrap_socket(self._rest.socket, server_side=True)
        self._events = serve(self._websocket, "127.0.0.1", 0, ssl=context)
        for server in (self._rest, self._events):
            threading.Thread(target=server.serve_forever, daemon=True).start()

    def end_session(self):
        """End the login session. The websocket stays open and gets no event."""
        self.listening.clear()
        self.session = None

    def attach(self, bot):
        """Point the driver of ``bot`` at the two local ports."""
        bot.driver = Driver({**bot.config, "port": self._rest.server_port,
                             "keepalive_delay": 0.1})
        bot.driver.options["port"] = self._events.socket.getsockname()[1]

    def post(self, user_id, channel_id, message, connection=None):
        """Publish a ``posted`` event, as the server does for each new post."""
        if self.session is None:
            return
        event = {"event": "posted",
                 "data": {"post": json.dumps({"id": "p", "message": message,
                                              "channel_id": channel_id,
                                              "user_id": user_id}),
                          "sender_name": "@" + self.users[user_id]},
                 "broadcast": {"channel_id": channel_id}, "seq": 1}
        try:
            (connection or self._sockets[-1]).send(json.dumps(event))
        except ConnectionClosed:
            pass

    def close(self):
        self._closed.set()
        self._events.shutdown()
        self._rest.shutdown()
        self._rest.server_close()

    def _websocket(self, websocket):
        challenge = json.loads(websocket.recv())
        if challenge["action"] != "authentication_challenge" or \
                challenge["data"]["token"] != self.session:
            return
        self._sockets.append(websocket)
        websocket.send(json.dumps({"event": "hello", "data": {},
                                   "broadcast": {}, "seq": 0}))
        websocket.send(json.dumps({"status": "OK", "seq_reply": 1}))
        self.listening.set()
        try:
            for _ in websocket:
                pass
        except ConnectionClosed:
            pass

    def _handler(standin):
        class Handler(BaseHTTPRequestHandler):
            def reply(self, status, body, **headers):
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                for name, value in headers.items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())

            def handle_api(self):
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length) or "{}")
                path = self.path.removeprefix("/api/v4")
                if path == "/users/login" and standin.hold_logins:
                    standin.held.set()
                    standin._closed.wait()
                    return None
                if path == "/users/login":
                    if (body["login_id"], body["password"]) != (LOGIN, standin.password):
                        standin.refused += 1
                        return self.reply(401, {"message": "bad login"})
                    standin.logins += 1
                    standin.session = f"stand-in-session-{standin.logins}"
                    return self.reply(200, standin.user(standin.bot_id),
                                      Token=standin.session)
                if self.headers.get("Authorization") != f"Bearer {standin.session}":
                    return self.reply(401, {"message": "no session"})
                _, kind, *rest = path.split("/")
                if rest == ["me"]:
                    standin.session_checks.put(self.headers["Authorization"])
                if kind == "users":
                    user_id = standin.bot_id if rest[0] == "me" else rest[0]
                    return self.reply(200, standin.user(user_id))
                if kind == "channels":
                    return self.reply(200, {"id": rest[0], **standin.channels[rest[0]]})
                if kind == "posts":
                    self.reply(201, body)
                    standin.posts.append((body["channel_id"], body["message"]))
                    standin.posted.set()
                    return standin.post(standin.bot_id, body["channel_id"], body["message"])
                return self.reply(404, {"message": path})

            do_GET = do_POST = handle_api

            def log_message(self, *args):
                pass

        return Handler

    def user(self, user_id):
        return {"id": user_id, "username": self.users[user_id],
                "email": f"{self.users[user_id]}@example.com"}
