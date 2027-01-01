import json,pathlib,datetime as dt,statistics as st
start={'site-leftovers':'2026-12-31 06:04','arsenal':'2026-12-31 16:13','work-report':'2026-12-31 21:09','viral-style-2':'2027-01-01 07:21','render-reuse':'2027-01-01 11:29','render-speed':'2027-01-01 13:54','s01-own-voice':'2027-01-01 11:29','render-tail':'2027-01-01 14:47','s01-own-voice-en':'2027-01-01 12:45','viral-kit':'2027-01-01 13:55'}
ask={'site-leftovers':'2026-12-31 08:31','arsenal':'2026-12-31 21:22','work-report':'2027-01-01 01:00','viral-style-2':'2027-01-01 10:52','render-reuse':'2027-01-01 13:36','render-speed':'2027-01-01 14:34','s01-own-voice':'2027-01-01 15:06','render-tail':'2027-01-01 16:00','s01-own-voice-en':'2027-01-01 16:25','viral-kit':'2027-01-01 17:10'}
F=dt.datetime.fromisoformat; rows=[]
for n in start:
    L=[json.loads(x) for x in pathlib.Path(f'data/loops/{n}/ledger.jsonl').read_text().splitlines() if x.strip()]
    m=next(r for r in reversed(L) if r['kind']=='merged'); M=F(m['merged_at'].replace('Z','+00:00')).astimezone().replace(tzinfo=None)
    rv=[r for r in L if r['kind']=='review' and r['result']=='已评']; j=[r for r in L if r['kind'] in('judge','mark')]
    must=sum(f['level']=='必改' for f in (rv[0].get('findings',[]) if rv else []))
    first=F(rv[0]['at']) if rv else None; last=F(j[-1]['at']) if j else None
    re_=(last-first).total_seconds()/60 if must and first and last and last>first else 0
    rows.append((M,n,(M-F(start[n])).total_seconds()/3600,(F(ask[n])-F(start[n])).total_seconds()/3600,must,re_))
rows.sort()
for r in rows: print(f'{r[1]:18}{r[2]:5.1f} 合 {r[3]:5.1f} 问  首评必改 {r[4]}  首评到最后一次判过/标完 {r[5]:.0f} 分')
print('合 中位 %.2f'%st.median(r[2] for r in rows),'问 中位 %.2f'%st.median(r[3] for r in rows))
print('先合的五件 %.2f 后合的五件 %.2f'%(st.median(r[2] for r in rows[:5]),st.median(r[2] for r in rows[5:])))
k=[r for r in rows if r[4]]; print('打回',len(k),'返工中位 %.0f 分'%st.median(r[5] for r in k),'占这几件总时长 %.0f%%'%(100*sum(r[5] for r in k)/60/sum(r[2] for r in k)))
