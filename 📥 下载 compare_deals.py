#!/usr/bin/env python3
"""Offline grocery comparison. Reads prices.json; writes deals.json.
No scraping or network access. Run: python3 compare_deals.py
"""
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / 'prices.json'
OUTPUT = ROOT / 'deals.json'
STORES = {'yellow': "PAK'nSAVE Kilbirnie", 'red': 'Woolworths Newtown / Kilbirnie', 'green': 'New World Newtown'}


def money(value):
    return f'${value:.2f}'


def calculate(data):
    if not isinstance(data, dict) or not isinstance(data.get('products'), list):
        raise ValueError('prices.json must contain a products array')
    result = []
    seen = set()
    for p in data['products']:
        if not isinstance(p, dict):
            continue
        pid = str(p.get('id', '')).strip()
        name = str(p.get('name', '')).strip()
        if not pid or not name or pid in seen:
            continue
        seen.add(pid)
        offers = p.get('offers', {})
        if not isinstance(offers, dict):
            continue
        valid = {}
        for store in STORES:
            offer = offers.get(store)
            if not isinstance(offer, dict) or offer.get('available') is not True:
                continue
            price = offer.get('price')
            if isinstance(price, bool) or not isinstance(price, (int, float)) or not (0 < price < 100000):
                continue
            valid[store] = {'price': round(price, 2), 'special': offer.get('special') is True}
        if not valid:
            continue
        cheapest_price = min(v['price'] for v in valid.values())
        winners = [s for s, v in valid.items() if v['price'] == cheapest_price]
        if len(winners) != 1:
            continue  # Equal cheapest prices: no unique winner.
        winner = winners[0]
        other_prices = [v['price'] for s, v in valid.items() if s != winner]
        saving = round(min(other_prices) - cheapest_price, 2) if other_prices else None
        special = valid[winner]['special']
        # Only recommend verified specials or a meaningful cross-store price gap.
        if len(valid) == 1:
            if not special:
                continue
            group = 'exclusive'
            reason = '仅有一家可用报价且标记为特价；不能确认是独家销售'
        elif not special and (saving is None or saving < 1):
            continue
        else:
            group = winner
            reason = ('该店标记为特价；' if special else '') + f'比下一家可比报价低 {money(saving)}'
        compare = ' · '.join(f'{STORES[s]} {money(v["price"])}' for s, v in valid.items())
        result.append({
            'group': group, 'name': name, 'price': cheapest_price,
            'saving': saving, 'essential': p.get('essential') is True,
            'reason': reason, 'compare': compare,
            'store': STORES[winner], 'product_id': pid,
        })
    result.sort(key=lambda x: (not x['essential'], -(x['saving'] or 0), x['name']))
    return {'updated_at': datetime.now(ZoneInfo('Pacific/Auckland')).strftime('%Y-%m-%d %H:%M'), 'items': result}


def main():
    if not INPUT.exists():
        print('Missing prices.json. Add verified input data first; deals.json was not changed.')
        return
    data = json.loads(INPUT.read_text(encoding='utf-8'))
    output = calculate(data)
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Created deals.json with {len(output["items"])} recommendations')


if __name__ == '__main__':
    main()
