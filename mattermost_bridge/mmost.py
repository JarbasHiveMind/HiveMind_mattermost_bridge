from mattermostdriver import Driver
from mattermostdriver.exceptions import (InvalidOrMissingParameters,
                                         NoAccessTokenProvided,
                                         NotEnoughPermissions)
from mattermostdriver.websocket import Websocket
from ovos_utils.log import LOG
from urllib.parse import urlsplit
import asyncio
import logging
import json
import ssl
import websockets


logging.getLogger("urllib3.connectionpool").setLevel("WARNING")
logging.getLogger("asyncio").setLevel("WARNING")
logging.getLogger("websockets.client").setLevel("WARNING")
logging.getLogger("websockets.protocol").setLevel("WARNING")


# seconds to wait before a new login: doubled after each failure
MIN_RECONNECT_WAIT = 1
MAX_RECONNECT_WAIT = 60
# seconds without an event before the bot asks if its session is still valid
SESSION_CHECK_INTERVAL = 60
# seconds without an answer before a request to the REST API fails
REQUEST_TIMEOUT = 30


class LoginRefused(Exception):
    """The server does not accept the credentials of the bot."""


class MMostBot:
    def __init__(self, mail, pswd, url, tags=None, debug=False,
                 request_timeout=REQUEST_TIMEOUT):
        """``url`` is a host name, or a URL with the scheme, port and path."""
        self.debug = debug
        server = urlsplit(url if "://" in url else "https://" + url)
        if server.scheme not in ("https", "http") or not server.hostname:
            raise ValueError(f"not a Mattermost server: {url!r}")
        if server.scheme == "http":
            LOG.warning("The Mattermost password is sent without encryption")
        self.config = {"url": server.hostname,
                       "login_id": mail,
                       "password": pswd,
                       "scheme": server.scheme,
                       "port": server.port or (443 if server.scheme == "https" else 80),
                       "basepath": server.path.rstrip("/") + "/api/v4",
                       "verify": True,
                       "request_timeout": request_timeout,
                       "debug": debug}
        self.driver = Driver(self.config)
        self.tags = tags or []
        self.login_refused = False
        self._stopped = False
        self._loop = None
        self._listener = None
        self._reconnect_wait = MIN_RECONNECT_WAIT

    @property
    def user_id(self):
        return self.driver.users.get_user(user_id='me')["id"]

    def listen(self):
        """Receive events until ``stop``. Raises when the login is refused."""
        self._stopped = False
        self.login_refused = False
        try:
            asyncio.run(self._listen())
        except asyncio.CancelledError:
            LOG.info("Mattermost listener stopped")

    def stop(self):
        """End ``listen``, from any thread."""
        self._stopped = True
        if self._loop:
            try:
                self._loop.call_soon_threadsafe(self._listener.cancel)
            except RuntimeError:
                pass  # listen has ended

    async def _listen(self):
        self._listener = asyncio.current_task()
        self._loop = asyncio.get_running_loop()
        self._reconnect_wait = MIN_RECONNECT_WAIT
        while not self._stopped:
            try:
                self._login()
                await self._receive_events()
            except LoginRefused:
                raise
            except Exception as e:
                LOG.warning(f"Mattermost connection lost: {e!r}. "
                            f"New login in {self._reconnect_wait} seconds")
            wait = self._reconnect_wait
            self._reconnect_wait = min(wait * 2, MAX_RECONNECT_WAIT)
            await asyncio.sleep(wait)

    def _login(self):
        try:
            self.driver.login()
        except (InvalidOrMissingParameters, NoAccessTokenProvided,
                NotEnoughPermissions) as e:
            # not tried again: Mattermost locks an account after a number of
            # failed attempts
            self.login_refused = True
            raise LoginRefused(f"Mattermost refused the login: {e}") from e

    async def _receive_events(self):
        """Pass on the events of one connection, until it or the session ends."""
        options = self.driver.options
        tls = options["scheme"] == "https"
        url = "{}://{}:{}{}/websocket".format("wss" if tls else "ws",
                                              options["url"], options["port"],
                                              options["basepath"])
        # mattermostdriver makes a server-side TLS context, and Python refuses
        # to open a client connection with it
        context = ssl.create_default_context() if tls else None
        async with websockets.connect(url, ssl=context) as websocket:
            await Websocket(options, self.driver.client.token) \
                ._authenticate_websocket(websocket, self.event_handler)
            while True:
                try:
                    event = await asyncio.wait_for(websocket.recv(),
                                                   SESSION_CHECK_INTERVAL)
                except asyncio.TimeoutError:
                    # when a session ends, Mattermost keeps the websocket open
                    # and sends no more events
                    self.driver.users.get_user("me")
                else:
                    await self.event_handler(event)

    async def event_handler(self, event):
        event = json.loads(event)
        event_type = event.get("event", "")
        if event_type == "hello":
            self._reconnect_wait = MIN_RECONNECT_WAIT
            self.on_connect(event)
        elif event_type == "status_change":
            self.on_status_change(event)
        elif event_type == "typing":
            self.on_typing(event)
        elif event_type == "posted":
            self.on_message(event)
        elif event_type == "channel_viewed":
            self.on_viewed(event)
        elif event_type == "preferences_changed":
            self.on_preferences_changed(event)
        elif event_type == "post_deleted":
            self.on_post_deleted(event)
        elif event_type == "user_added":
            self.on_user_added(event)
        elif event_type == "user_removed":
            self.on_user_removed(event)
        else:
            LOG.debug(event)

    def on_connect(self, event):
        LOG.info("Connected")

    def on_status_change(self, event):
        user_id = event["data"]["user_id"]
        status = event["data"]["status"]

        user_data = self.driver.users.get_user(user_id=user_id)
        username = user_data["username"]
        email = user_data["email"]

        LOG.info(username + ":" + status)

    def on_typing(self, event):
        user_id = event["data"]["user_id"]
        channel_id = event["broadcast"]["channel_id"]

        channel_data = self.driver.channels.get_channel(channel_id)
        channel_name = channel_data["name"]

        user_data = self.driver.users.get_user(user_id=user_id)
        username = user_data["username"]

        if channel_data["type"] == "D":
            LOG.info(username + " is typing a direct message")
        else:
            LOG.info(username + " is typing a message in channel: " + channel_name)

    def on_message(self, event):
        post = event["data"]["post"]
        post = json.loads(post)
        sender = event["data"]["sender_name"]
        msg = post["message"]
        channel_id = post["channel_id"]
        user_id = post["user_id"]

        channel_data = self.driver.channels.get_channel(channel_id)
        channel_name = channel_data["name"]

        if channel_data["type"] == "D":
            # direct_message
            if user_id != self.user_id:
                self.on_direct_message(event)
        else:
            if user_id != self.user_id:
                mention = False
                for tag in self.tags:
                    if tag in msg:
                        mention = True
                        break
                if mention:
                    self.on_mention(event)
                else:
                    LOG.info("New message at channel: " + channel_name)
                    LOG.info(sender + " said: " + msg)

    def on_mention(self, event):
        post = event["data"]["post"]
        post = json.loads(post)
        # Mattermost puts an @ before the name
        sender = event["data"]["sender_name"].removeprefix("@")
        msg = post["message"]
        channel_id = post["channel_id"]
        user_id = post["user_id"]
        channel_data = self.driver.channels.get_channel(channel_id)
        channel_name = channel_data["name"]

        for tag in self.tags:
            msg = msg.replace(tag, "")

        LOG.info("New mention at channel: " + channel_name)
        LOG.info(sender + " said: " + msg)

        self.handle_mention(msg, sender, channel_id)

    def on_user_added(self, event):
        user_id = event["data"]["user_id"]
        channel_id = event["broadcast"]["channel_id"]

        if user_id != self.user_id:
            user_data = self.driver.users.get_user(user_id=user_id)
            username = user_data["username"]
            self.send_message(channel_id, "hello @"+username)
        else:
            self.send_message(channel_id, "Blip Blop, I am a Bot!")

    def on_user_removed(self, event):
        user_id = event["broadcast"]["user_id"]
        #channel_id = event["data"]["channel_id"]
        #remover_id = event["data"]["remover_id"]

    def on_direct_message(self, event):
        post = event["data"]["post"]
        post = json.loads(post)
        # Mattermost puts an @ before the name
        sender = event["data"]["sender_name"].removeprefix("@")
        msg = post["message"]
        channel_id = post["channel_id"]

        for tag in self.tags:
            msg = msg.replace(tag, "")

        LOG.info("Direct Message from: " + sender)
        LOG.info("Message: " + msg)
        # echo
        self.handle_direct_message(msg, sender, channel_id)

    def on_viewed(self, event):
        channel_id = event["data"]["channel_id"]
        user_id = event["broadcast"]["user_id"]

    def on_preferences_changed(self, event):
        preferences = json.loads(event["data"]["preferences"])
        for pref in preferences:
            user_id = pref["user_id"]
            category = pref["category"]
            value = pref["value"]
            LOG.debug(category + ":" + value)

    def on_post_deleted(self, event):
        msg = event["data"]["message"]

    def send_message(self, channel_id, message, file_paths=None):
        file_paths = file_paths or []
        file_ids = []
        # TODO not working
        #for f in file_paths:
        #    file_id = self.driver.files.upload_file(
        #        channel_id=channel_id,
        #        files = {'files': (f, open(f))}
        #    )['file_infos'][0]['id']
        #    file_ids.append(file_id)

        post = {
            'channel_id': channel_id,
            'message': message}
        if len(file_ids):
            post["file_ids"] = file_ids

        self.driver.posts.create_post(options=post)

    # Relevant handlers
    def handle_direct_message(self, message, sender, channel_id):
        pass

    def handle_mention(self, message, sender, channel_id):
        pass

