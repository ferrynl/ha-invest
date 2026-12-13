import os
import sys
import json
import tempfile
import threading
import unittest
import http.client
import importlib
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'portfolio' / 'app'))

class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        with patch.dict(os.environ, {'DATA_DIR': cls.tmp.name}):
            cls.module = importlib.reload(sys.modules['server']) if 'server' in sys.modules else importlib.import_module('server')
        cls.http = cls.module.BoundedHTTPServer(('127.0.0.1', 0), cls.module.Handler)
        cls.worker = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        cls.worker.join()
        cls.tmp.cleanup()

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.http.server_port, timeout=15)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            response = conn.getresponse()
            return response.status, response.read(), dict(response.getheaders())
        finally:
            conn.close()

    def test_frontend_and_api(self):
        for path in ['/', '/style.css', '/reports.css', '/reports.js', '/report-charts.js', '/app.js', '/pages.js', '/chart.js', '/chart-view.js', '/api/state']:
            status, body, headers = self.request('GET', path)
            self.assertEqual(status, 200)
            self.assertGreater(len(body), 0)
            self.assertEqual(headers['Cache-Control'], 'no-store' if path in ('/','/api/state') else 'private, max-age=86400, immutable')

    def test_import_guides_and_broker_media_are_served_locally(self):
        from html.parser import HTMLParser
        class Pages(HTMLParser):
            def __init__(self):super().__init__();self.pages=[];self.ids=[]
            def handle_starttag(self,tag,attrs):
                attrs=dict(attrs)
                if 'data-page' in attrs:self.pages.append(attrs['data-page'])
                if 'id' in attrs:self.ids.append(attrs['id'])
        code,body,_=self.request('GET','/')
        self.assertEqual(code,200)
        markup=Pages();markup.feed(body.decode())
        for route in ('imports','import-trading212','import-traderepublic','import-revolut','import-voorbeeld','import-geschiedenis'):
            self.assertEqual(markup.pages.count(route),1,route)
        self.assertEqual(len(markup.ids),len(set(markup.ids)))
        for name in ('trading212','traderepublic','revolut','trading212-upload','traderepublic-upload','revolut-upload','preview'):
            code,data,headers=self.request('GET','/broker-media/'+name+'.png')
            self.assertEqual(code,200,name)
            self.assertEqual(headers['Content-Type'],'image/png')
            self.assertTrue(data.startswith(b'\x89PNG\r\n\x1a\n'),name)

    def test_world_map_data_and_flags_are_served_locally(self):
        code,body,headers=self.request('GET','/world-countries.json')
        self.assertEqual(code,200);self.assertTrue(headers['Content-Type'].startswith('application/json'))
        countries=json.loads(body);self.assertTrue(any(c['code']=='NL' and c['path'] for c in countries))
        code,body,headers=self.request('GET','/flags/nl.svg');self.assertEqual(code,200)
        self.assertEqual(headers['Content-Type'],'image/svg+xml');self.assertIn(b'<svg',body)
        self.assertEqual(self.request('GET','/country-map.js')[0],200)

    def test_report_history_endpoint_validates_scope(self):
        status, body, _ = self.request('GET', '/api/reports/history?account_id=all')
        self.assertEqual(status, 200)
        self.assertIn('currencies', json.loads(body))
        self.assertEqual(self.request('GET', '/api/reports/history?account_id=999999')[0], 400)
        self.assertEqual(self.request('GET', '/api/reports/history?instrument=invalid')[0], 400)

    def test_persistent_settings_and_version_information(self):
        headers={'Content-Type':'application/json','X-Portfolio-Request':'1'}
        self.assertEqual(self.request('POST','/api/settings',json.dumps({'default_range':'3M'}),headers)[0],200)
        status,data,_=self.request('GET','/api/state')
        state=json.loads(data)
        self.assertEqual(state['settings']['default_range'],'3M')
        from migrations import SCHEMA_VERSION
        self.assertEqual(state['database_version'],SCHEMA_VERSION)
        from version import APP_VERSION
        self.assertEqual(state['app_version'],APP_VERSION)
        self.assertEqual(self.request('POST','/api/settings',json.dumps({'default_range':'bad'}),headers)[0],400)

    def test_purchase_backup_and_reject_cross_site_write(self):
        body = json.dumps(dict(name='Apple', symbol='AAPL', exchange='NASDAQ', quantity='2', price='200', currency='USD', purchased_on=(date.today()-timedelta(days=7)).isoformat()))
        self.assertEqual(self.request('POST', '/api/purchases', body)[0], 403)
        headers = {'Content-Type': 'application/json', 'X-Portfolio-Request': '1'}
        self.assertEqual(self.request('POST', '/api/purchases', body, headers)[0], 201)
        status, data, _ = self.request('GET', '/api/state')
        self.assertEqual(json.loads(data)['positions'][0]['cost'], '400')
        payment=json.dumps(dict(symbol='AAPL',exchange='NASDAQ',currency='USD',amount='3.25',paid_on=(date.today()-timedelta(days=6)).isoformat()))
        self.assertEqual(self.request('POST','/api/dividends',payment,headers)[0],201)
        status,data,_=self.request('GET','/api/state')
        self.assertEqual(json.loads(data)['positions'][0]['dividend'],'3.25')
        self.assertEqual(self.request('POST','/api/dividends',payment)[0],403)
        status, backup, headers = self.request('GET', '/api/backup')
        self.assertEqual(status, 200)
        self.assertTrue(backup.startswith(b'SQLite format 3'))
        self.assertIn('attachment;', headers['Content-Disposition'])
        self.assertEqual(self.request('POST', '/api/purchases', '[]', headers={'Content-Type': 'application/json', 'X-Portfolio-Request': '1'})[0], 400)

    def test_search_prioritizes_saved_ticker(self):
        listing = dict(name='Monster Beverage', symbol='MNST', exchange='NASDAQ', currency='USD')
        purchase = dict(listing, quantity='2', price='50', purchased_on=date.today().isoformat())
        headers = {'Content-Type': 'application/json', 'X-Portfolio-Request': '1'}
        self.assertEqual(self.request('POST', '/api/purchases', json.dumps(purchase), headers)[0], 201)
        fund = dict(name='VanEck ETF', symbol='FSMTV.DE', exchange='XETRA', currency='EUR')
        with patch('web.search_stocks', return_value=[fund, listing]):
            status, body, _ = self.request('GET', '/api/search?q=%20mnst%20')
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)['results'], [listing, fund])
        with patch('web.search_stocks', side_effect=TimeoutError):
            status, body, _ = self.request('GET', '/api/search?q=mnst')
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)['results'], [listing])

    def test_search_prioritizes_exact_remote_ticker_over_alternative_listing(self):
        exact = dict(name='Monster Beverage', symbol='MNST', exchange='NASDAQ', currency='USD')
        alternate = dict(name='Example', symbol='MNST.AS', exchange='AMSTERDAM', currency='EUR')
        with patch('web.search_stocks', side_effect=[[alternate, exact], [alternate]]):
            status, body, _ = self.request('GET', '/api/search?q=mnST')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['results'], [exact, alternate])

    def test_search_falls_back_to_the_exact_dublin_listing(self):
        ads = dict(name='Ryanair ADS', symbol='RYAAY', exchange='NASDAQ', currency='USD')
        dublin = dict(name='Ryanair', symbol='RYA.IR', exchange='DUBLIN', currency='EUR')
        with (
            patch('web.search_stocks', return_value=[ads]),
            patch('web.resolve_listing', return_value=dublin) as resolve,
        ):
            status, body, _ = self.request('GET', '/api/search?q=RYA')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['results'], [dublin, ads])
        resolve.assert_called_once_with('RYA.IR', store=self.module.store)

    def test_newmont_alias_and_isin_offer_only_the_verified_share_listings(self):
        for query in ('nem1', 'US6516391066'):
            with self.subTest(query=query), patch('web.search_stocks') as search:
                status, body, _ = self.request('GET', '/api/search?q=' + query)
                self.assertEqual(status, 200)
                rows = json.loads(body)['results']
                self.assertEqual(
                    [(row['symbol'], row['exchange'], row['currency']) for row in rows],
                    [('NMM.DE', 'XETRA', 'EUR'), ('NMM.F', 'FRANKFURT', 'EUR'), ('NEM', 'NYSE', 'USD')],
                )
                search.assert_not_called()

    def test_unverified_ticker_reports_how_to_find_the_listing(self):
        with patch('web.search_stocks', return_value=[]), patch('web.resolve_listing') as resolve:
            status, body, _ = self.request('GET', '/api/search?q=ZZUNKNOWN')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['results'], [])
        self.assertIn('ISIN', json.loads(body)['hint'])
        resolve.assert_not_called()

    def test_search_validation_and_provider_failure(self):
        self.assertEqual(self.request('GET', '/api/search?q=a')[0], 400)
        self.assertEqual(self.request('GET', '/api/listing?symbol=bad%20symbol')[0],400)
        with patch('web.resolve_listing',return_value={'symbol':'EQGB.L','exchange':'LONDON','currency':'GBX','name':'Example'}):
            status,body,_=self.request('GET','/api/listing?symbol=EQGB.L');self.assertEqual(status,200);self.assertEqual(json.loads(body)['currency'],'GBX')
        with patch('web.search_stocks', return_value=[dict(name='Apple', symbol='AAPL', exchange='NASDAQ', currency='USD')]) as search:
            status, body, _ = self.request('GET', '/api/search?q=ap')
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)['results'][0]['symbol'], 'AAPL')
            self.assertEqual(search.call_args_list, [call('ap',store=self.module.store), call('AP.AS',store=self.module.store)])
        with patch('web.search_stocks', side_effect=TimeoutError):
            self.assertEqual(self.request('GET', '/api/search?q=ap')[0], 502)
