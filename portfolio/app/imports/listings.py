"""ISIN listing hints from issuer exchange tables. Chart metadata is still validated.

Vanguard: fund-docs.vanguard.com factsheets 9679, 9503 and 9678.
Invesco/LSE: IE00BYVTMV98, EQGB on London Stock Exchange.
These are share-class identities, never fuzzy fund-name substitutions.
"""
# Issuer-backed identities for Revolut exports with broker-specific tickers.
REVOLUT_ISIN_LISTINGS={
    'NL0000235190':dict(symbol='AIR.PA',exchange='PARIS',currency='EUR',name='Airbus SE'),
    'FR0000120073':dict(symbol='AI.PA',exchange='PARIS',currency='EUR',name='Air Liquide SA'),
    'DE0006452907':dict(symbol='NEM.DE',exchange='XETRA',currency='EUR',name='Nemetschek SE'),
}

def known_listing(provider,row):
    if row.get('kind') not in ('BUY','SELL','DIVIDEND','SPLIT'):
        return None
    ticker=row['ticker'].upper()
    isin=(row['raw'].get('ISIN') or '').strip().upper()
    currency=row.get('currency')
    day=row.get('day') or '9999'
    if provider=='revolut' and currency=='EUR':
        return REVOLUT_ISIN_LISTINGS.get(isin)
    if (provider=='revolut' and ticker=='WOLF.OLD' and currency=='USD'
            and isin in ('','US9778521024') and day<'2025-09-29'):
        return dict(symbol='WOLF.OLD',exchange='NYSE',currency='USD',name='Wolfspeed Inc. (historical)')
    if provider=='trading212' and ticker=='EPIX' and currency=='USD' and isin in ('','CA29668H7085'):
        if day<='2025-10-09' or (row['kind']=='SELL' and day=='2025-10-16'):
            return {k:v for k,v in HISTORICAL_LISTINGS['CA29668H7085'].items() if k!='last_day'}
    return None

CATALOGUE={
 # Exact share classes confirmed by Deutsche Börse; Yahoo metadata is validated.
 # live.deutsche-boerse.com/equity/{dividend-15-split-a-cd-15,byd-h,
 # xiaomi-corp-cl-b,alphabet-inc-class-a}; rheinmetall.com share/basic-information.
 'CA25537R1091':['641.F'],
 'CNE100000296':['BY6.F'],
 'DE0007030009':['RHM.DE'],
 'KYG9830T1067':['3CP.F'],
 'US02079K3059':['ABEA.DE','ABEA.F','GOOGL'],
 # Newmont common shares: live.deutsche-boerse.com/equity/newmont-mining-corp.
 'US6516391066':['NMM.DE','NMM.F','NEM'],
 'US02919L8853':['AREB'],
 'CA29668H7085':['EPIX'],
 'NL0009272756':['TMX.AS'],
 'NL0009272749':['TDT.AS'],
 'ES0113860A34':['SAB.MC'],
 'ES0180907000':['UNI.MC'],
 'US88032Q1094':['TCEHY'],
 'US02209S1033':['MO'],
 'BE0003717312':['SOF.BR'],
 'IE00BK5BQT80':['VWCE.AS','VWCE.DE','VWCE.MI','VWRA.L','VWRP.L'],
 'IE00B3XXRP09':['VUSA.AS','VUSA.DE','VUSA.MI','VUSA.L','VUSD.L'],
 'IE00BK5BR733':['VFEA.DE','VFEA.MI','VFEA.L'],
 'IE00BYVTMV98':['EQGB.L'],
}

# NEM1 is accepted as a search alias for the user's confirmed Newmont ISIN.
# These are choices in the search UI. Selecting one still validates chart metadata.
NEWMONT_SHARE_LISTINGS = (
    dict(symbol='NMM.DE', exchange='XETRA', currency='EUR', name='Newmont Corporation'),
    dict(symbol='NMM.F', exchange='FRANKFURT', currency='EUR', name='Newmont Corporation'),
    dict(symbol='NEM', exchange='NYSE', currency='USD', name='Newmont Corporation'),
)

# Historical identities remain usable for the ledger after a delisting. These
# mappings do not assert that a current quote exists and never supply a price.
# Sources: VanEck product list / merger FAQ; Nasdaq ECA2025-551.
HISTORICAL_LISTINGS={
 'CA29668H7085':dict(symbol='EPIX',exchange='NASDAQ',currency='USD',name='ESSA Pharma Inc.',last_day='2025-10-09'),
 'NL0009272756':dict(symbol='TMX.AS',exchange='AMSTERDAM',currency='EUR',name='VanEck AMX UCITS ETF',last_day='2025-10-03'),
}

# Trading 212 instrument AREB.US identifies this exact share class on OTC.
# https://www.trading212.com/trading-instruments/invest/AREB.US
BROKER_LISTINGS={
 # Citi Depositary Receipts and OTC Markets confirm this exact ADR.
 ('trading212','US2017123041'):dict(symbol='CIBEY',exchange='OTC',currency='USD',name='Commercial International Bank (Egypt)'),
 # Apollo's A2 UNH share class is an unlisted ELTIF, not a Yahoo ticker.
 # www.apollo.com/agpm-eltif ; source quantity/price remain the purchase basis.
 ('traderepublic','LU3170240538'):dict(symbol='LU3170240538',exchange='PRIVATE',currency='EUR',name='Apollo Global Private Markets ELTIF A2 UNH'),
 ('trading212','US02919L8853'):dict(symbol='AREB',exchange='OTC',currency='USD',name='American Rebel Holdings Inc.'),
}
