# SPDX-License-Identifier: AGPL-3.0-or-later

import unittest
from itertools import count
from unittest.mock import Mock, call, patch


class TextTest(unittest.TestCase):
    def setUp(self):
        uart = Mock()
        uart.read.return_value = b'RX_OK'
        clock = Mock()
        clock.ticks_ms.side_effect = count(0, 1000)
        modules = {'machine': Mock(), 'uos': Mock(), 'time': clock}
        modules['machine'].UART.return_value = uart
        with patch.dict('sys.modules', modules):
            from servy import leddy
        self.leddy = leddy
        self.write = uart.write

    def test_plain_text_uses_the_original_encoding(self):
        self.leddy.text('Welkom!')
        self.assertEqual(self.write.call_args_list[0], call(b'\nTWelkom!\n'))

    def test_text_sends_font_bytes(self):
        self.leddy.text(r'I \x80 \x81\x82')
        self.assertEqual(self.write.call_args_list, [
            call(b'\nTI \x80 \x81\x82\n'), call(b'\nMT\n')
        ])

    def test_scrolling_text_preserves_utf8_around_font_bytes(self):
        self.leddy.scrolling_text(r'café \xAf\xff')
        self.assertEqual(self.write.call_args_list, [
            call(b'\nTcaf\xc3\xa9 \xaf\xff\n'), call(b'\nMS\n')
        ])

    def test_double_backslash_keeps_an_escape_literal(self):
        self.leddy.text(r'\\x80 \\ \x80')
        self.assertEqual(self.write.call_args_list[0], call(b'\nT\\x80 \\ \x80\n'))

    def test_unknown_truncated_and_control_escapes_stay_literal(self):
        text = '\\x0a \\x00 \\x7f \\xg4 \\n \\x8 \\'
        self.leddy.scrolling_text(text)
        self.assertEqual(self.write.call_args_list[0], call(b'\nT' + text.encode() + b'\n'))
