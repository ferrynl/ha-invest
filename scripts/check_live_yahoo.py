"""Opt-in live acceptance of the actual Home Invest Yahoo provider."""
import json
import math
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'portfolio' / 'app'))
from provider import fetch_quote, error_details
from storage import Store

LISTINGS = (
    ('MNST', 'NASDAQ', 'USD'),
    ('RYA.IR', 'DUBLIN', 'EUR'),
    ('NMM.DE', 'XETRA', 'EUR'),
    ('NMM', 'FRANKFURT', 'EUR'),
    ('NEM', 'NYSE', 'USD'),
)


def main():
    failed = False
    with tempfile.TemporaryDirectory() as folder:
        store = Store(folder)
        for symbol, exchange, currency in LISTINGS:
            result = dict(symbol=symbol, expected_exchange=exchange, expected_currency=currency)
            try:
                price, stamp = fetch_quote('', symbol, exchange, currency, store=store, ttl=0)
                age = (datetime.now(timezone.utc) - datetime.fromisoformat(stamp)).total_seconds()
                if not math.isfinite(float(price)) or float(price) <= 0 or not -300 <= age <= 7 * 86400:
                    raise ValueError('Invalid or stale quote')
                result.update(status='passed', exchange=exchange, currency=currency,
                              price=str(price), quote_time=stamp, quote_age_seconds=round(age))
            except Exception as error:
                failed = True
                result.update(status='failed', error=error_details(error))
            print(json.dumps(result, ensure_ascii=False), flush=True)
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
