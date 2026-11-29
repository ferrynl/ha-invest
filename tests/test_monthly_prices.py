"""Regression coverage for the monthly return price feed."""
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'portfolio/app'))
from diagnostics import ActionError
from provider import fetch_monthly_prices


def chart(symbol, exchange, currency, observations):
    return {'chart': {'result': [{
        'meta': {'symbol': symbol, 'exchangeName': exchange, 'currency': currency,
                 'exchangeTimezoneName': 'UTC'},
        'timestamp': [int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())
                      for day, _ in observations],
        'indicators': {'quote': [{'close': [close for _, close in observations]}],
                       'adjclose': [{'adjclose': [1] * len(observations)}]},
    }]}}


class MonthlyPricesTest(unittest.TestCase):
    def test_london_uses_last_daily_close_and_bypasses_old_monthly_cache(self):
        history = chart('III.L', 'LSE', 'GBp', [
            ('2024-03-28', 2809), ('2024-02-29', 2468),
            ('2024-03-27', 2788), ('2024-03-29', None), ('2024-04-30', 2876),
        ])
        with patch('provider._payload', return_value=history) as request:
            self.assertEqual(fetch_monthly_prices('III.L', 'LONDON', 'GBX', None), [
                {'day': '2024-02-01', 'price': '2468'},
                {'day': '2024-03-01', 'price': '2809'},
                {'day': '2024-04-01', 'price': '2876'},
            ])
            self.assertEqual(parse_qs(urlsplit(request.call_args.args[0].full_url).query)['interval'], ['1d'])
            self.assertTrue(request.call_args.args[4].endswith('|1d'))
            self.assertEqual(fetch_monthly_prices('III.L', 'LONDON', 'GBP', None)[1]['price'], '28.09')

    def test_other_listing_keeps_monthly_feed_and_checks_currency(self):
        history = chart('AAPL', 'NMS', 'USD', [('2024-03-01', 171)])
        with patch('provider._payload', return_value=history) as request:
            self.assertEqual(fetch_monthly_prices('AAPL', 'NASDAQ', 'USD', None), [
                {'day': '2024-03-01', 'price': '171'},
            ])
            self.assertEqual(parse_qs(urlsplit(request.call_args.args[0].full_url).query)['interval'], ['1mo'])
            with self.assertRaises(ActionError):
                fetch_monthly_prices('AAPL', 'NASDAQ', 'EUR', None)
