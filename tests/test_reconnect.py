"""Synthetic reconnect events, using actual application method bodies."""
import ast
import asyncio
from pathlib import Path
import types
import unittest
from unittest.mock import AsyncMock, Mock


def bot_methods():
    path = Path(__file__).resolve().parents[1] / 'core/bot.py'
    tree = ast.parse(path.read_text(encoding='utf-8'))
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef))
    methods = [node for node in cls.body if isinstance(node, ast.AsyncFunctionDef) and node.name in ('on_ready', 'on_resumed', 'on_disconnect', '_send_safe')]
    namespace = {'asyncio': asyncio, '_log': Mock(), 'time': types.SimpleNamespace(time=lambda: 100), 'ZeiFlowHuman': Mock()}
    exec(compile(ast.Module(body=methods, type_ignores=[]), str(path), 'exec'), namespace)
    return namespace


class ReconnectEventTests(unittest.TestCase):
    def test_initial_ready_event_after_stop_does_not_initialize_account(self):
        bot = types.SimpleNamespace(active=False, is_ready=False, paused=True, _already_ready=False)
        asyncio.run(bot_methods()['on_ready'](bot))
        self.assertFalse(bot.is_ready)
        self.assertFalse(bot._already_ready)

    def test_resumed_restores_ready_without_reinitializing_or_unpausing(self):
        methods = bot_methods()
        self.assertIn('on_resumed', methods, 'RESUMED event has no application readiness handler')
        for paused in (False, True):
            async def scenario():
                check = AsyncMock(return_value=True)
                bot = types.SimpleNamespace(active=True, is_ready=True, paused=paused, _already_ready=True,
                                            _managed_ready_check=check, user=types.SimpleNamespace(name='synthetic'))
                bot.on_resumed = types.MethodType(methods['on_resumed'], bot)
                await methods['on_disconnect'](bot)
                self.assertFalse(bot.is_ready)
                await bot.on_resumed()
                self.assertTrue(bot.is_ready)
                self.assertEqual(bot.paused, paused)
                self.assertEqual(check.await_count, 1)
                await methods['on_ready'](bot)
                self.assertEqual(check.await_count, 2)
            asyncio.run(scenario())

    def test_late_resume_after_stop_or_failed_readiness_does_not_enable_account(self):
        methods = bot_methods()
        self.assertIn('on_resumed', methods)
        for active, approved in ((False, True), (True, False)):
            bot = types.SimpleNamespace(active=active, is_ready=False, paused=True, _already_ready=True,
                                        _managed_ready_check=AsyncMock(return_value=approved))
            asyncio.run(methods['on_resumed'](bot))
            self.assertFalse(bot.is_ready)
            self.assertTrue(bot.paused)

    def test_disconnect_during_channel_fetch_never_sends_queued_message(self):
        method = bot_methods()['_send_safe']
        async def scenario():
            channel = types.SimpleNamespace(send=AsyncMock())
            bot = types.SimpleNamespace(is_ready=True, active=True, paused=False, warmup_until=0,
                throttle_until=0, config={'stealth': {'typing_enabled': False}}, last_sent_time=0,
                min_command_interval=0, channel_id=123, command_lock=asyncio.Lock(), _fix_command=lambda x:x,
                get_channel=lambda key:None, log=Mock())
            async def fetch(identifier):
                bot.is_ready=False
                return channel
            bot.fetch_channel=fetch
            self.assertFalse(await method(bot,'synthetic'))
            channel.send.assert_not_awaited()
        asyncio.run(scenario())

    def test_disconnect_while_resume_is_checking_does_not_restore_stale_ready(self):
        methods = bot_methods()
        async def scenario():
            bot = types.SimpleNamespace(active=True, is_ready=False, paused=False, _already_ready=True)
            async def check(instance):
                await methods['on_disconnect'](instance)
                return True
            bot._managed_ready_check = check
            await methods['on_resumed'](bot)
            self.assertFalse(bot.is_ready)
        asyncio.run(scenario())
