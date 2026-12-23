"""Offline check of the final WebSocket URL and headers. Values are placeholders.

websockets and aiohttp are replaced by stand-ins, so nothing is installed or opened:

    python -m unittest
"""
import asyncio
import importlib
import os
import sys
import types
import unittest
from unittest import mock


class Stop(BaseException):
    """Ends the bot's reconnect loop after its first connect."""


class Session:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        return False


def connects(env):
    """[(url, headers)] that main.py opens with these env vars."""
    calls = []

    def connect(url, additional_headers=None):
        calls.append((url, additional_headers))
        raise Stop

    client = types.ModuleType("websockets.asyncio.client")
    client.connect = connect
    aiohttp = types.ModuleType("aiohttp")
    aiohttp.ClientSession = Session
    fakes = {
        "websockets": types.ModuleType("websockets"),
        "websockets.asyncio": types.ModuleType("websockets.asyncio"),
        "websockets.asyncio.client": client,
        "aiohttp": aiohttp,
    }
    with mock.patch.dict(sys.modules, fakes), mock.patch.dict(os.environ, env, clear=True):
        sys.modules.pop("main", None)
        main = importlib.import_module("main")
        try:
            asyncio.run(main.run())
        except Stop:
            pass
    return calls


X = ("wss://ws.normal.1322.io/ws/normal", {"X-API-Key": "x-key"})


class WebSocketUrl(unittest.TestCase):
    def test_x_only(self):
        self.assertEqual(connects({"API_KEY": "x-key"}), [X])

    def test_x_and_binance_square(self):
        env = {"API_KEY": "x-key", "BINANCE_WS_PATH": "/ws/0a1b2c", "BINANCE_WS_KEY": "ws_binance"}
        self.assertEqual(connects(env), [X, ("wss://binance.1322.io/ws/0a1b2c?key=ws_binance", None)])

    def test_binance_square_without_its_ws_key_is_skipped(self):
        self.assertEqual(connects({"API_KEY": "x-key", "BINANCE_WS_PATH": "ws/0a1b2c"}), [X])


if __name__ == "__main__":
    unittest.main()
