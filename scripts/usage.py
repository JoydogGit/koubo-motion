"""Local DSH event metering, explicit Flash prices in yuan per million. No account access."""
from pathlib import Path
import argparse,json,re
from datetime import datetime,timedelta,timezone
from decimal import Decimal
p=argparse.ArgumentParser()
p.add_argument('job',type=Path)
p.add_argument('--rates',nargs=3,metavar=('NEW','HIT','OUTPUT'),type=Decimal,required=True)
p.add_argument('--takes',nargs='+',required=True)
a=p.parse_args()
lines=['take\tBeijing\tinput_uncached\tcache_read\toutput\ttotal\tCNY_estimate']
cost=Decimal(0)
for take in a.takes:
    if not re.fullmatch('[A-Za-z0-9_-]+',take):raise ValueError('take')
    d=a.job/'run'/take
    info=json.loads((d/'call.json').read_text('utf8'))
    stamp=datetime.fromisoformat(info['started']).astimezone(timezone(timedelta(hours=8)))
    entries=[x['usage'] for x in map(json.loads,(d/'events.ndjson').read_text('utf8').splitlines()) if x.get('type')=='status' and x.get('usage')]
    if not entries:raise ValueError('No reported usage for '+take)
    for u in entries:
        counts=[u[k] for k in ['inputTokens','cacheReadTokens','outputTokens']]
        assert sum(counts)==u['totalTokens'] and not u.get('cacheWriteTokens'),'Review provider token accounting'
        amount=sum(x*y for x,y in zip(a.rates,counts))/1000000
        lines.append('\t'.join(map(str,[take,stamp.strftime('%Y-%m-%d %H:%M:%S'),*counts,sum(counts),format(amount,'.8f')])))
        cost+=amount
print('\n'.join(lines));print('CNY estimate',cost)
(a.job/'usage.tsv').write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')
