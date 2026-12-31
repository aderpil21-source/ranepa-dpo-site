"""Defensive Owl session authorization regression; no network or Telegram import."""
import ast
import hashlib
import hmac
import logging
import os
import re
import threading
import time
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FUNCTIONS = {'now_ts', 'valid_session_id', 'valid_secret', 'session_short',
             'rehydrate_session', 'add_event', 'get_session', 'clean_text',
             'handoff_events', 'handoff_message', 'auth_from_payload'}


class OperatorAuthTest(unittest.TestCase):
    def setUp(self):
        tree = ast.parse((ROOT / 'operator/app.py').read_text(encoding='utf-8'))
        tree.body = [node for node in tree.body
                     if isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS]
        for node in tree.body:
            node.decorator_list = []
        self.sid = 'synthetic_session_001'
        self.secret = 'a' * 32
        self.events = [{'id': 1, 'type': 'message', 'text': 'SYNTHETIC TEST ONLY'}]
        self.session = {'id': self.sid, 'short': '000000000001', 'secret': self.secret,
                        'status': 'active', 'events': self.events, 'updated_at': int(time.time()),
                        'next_event_id': 2, 'recovered': False}
        self.messages = []
        self.req = types.SimpleNamespace(args={'session_id': self.sid,
                                               'secret': 'b' * 32, 'after': '0'})
        self.ns = dict(re=re, threading=threading, hashlib=hashlib, hmac=hmac,
                       logging=logging, os=os, time=time,
                       lock=threading.RLock(), sessions={self.sid: self.session},
                       short_to_session={}, SESSION_TTL_SECONDS=7200,
                       request=self.req, jsonify=lambda value: value,
                       reject_origin=lambda: None,
                       parse_payload=lambda: dict(session_id=self.req.args['session_id'],
                                                  secret=self.req.args['secret'],
                                                  text='SYNTHETIC TEST ONLY'),
                       send_user_message_card=lambda *args: self.messages.append(args))
        exec(compile(tree, 'mocked-operator.py', 'exec'), self.ns)

    def rejected(self):
        self.assertEqual(self.ns['handoff_events']()[1], 403)
        self.assertEqual(self.ns['handoff_message']()[1], 403)
        self.assertFalse(self.messages)

    def test_wrong_secret(self):
        self.rejected()
        self.assertEqual(self.session['secret'], self.secret)

    def test_matching_secret_preserves_legitimate_access(self):
        self.req.args['secret'] = self.secret
        self.assertEqual(self.ns['handoff_events']()['events'], self.events)
        self.assertTrue(self.ns['handoff_message']()['ok'])
        self.assertEqual(len(self.messages), 1)

    def test_unknown_session_cannot_be_created_by_poll(self):
        self.req.args['session_id'] = 'synthetic_unknown_001'
        self.rejected()
        self.assertNotIn(self.req.args['session_id'], self.ns['sessions'])

    def test_recovered_blank_secret_cannot_be_claimed(self):
        recovery_id = 'synthetic_recovered_001'
        row = self.ns['rehydrate_session'](recovery_id)
        self.req.args['session_id'] = recovery_id
        self.rejected()
        self.assertEqual(row['secret'], '')


if __name__ == '__main__':
    unittest.main()
