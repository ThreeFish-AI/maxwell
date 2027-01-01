import contextlib,io,datetime as dt
with contextlib.redirect_stdout(io.StringIO()):
    from rework import ALL,FIX,A,B,REL
def pairs(g,days,until):
    any_=n=0
    for x in sorted(g,key=lambda x:x['m']):
        if REL.match(x['b']) or x['m']+dt.timedelta(days=days)>until: continue
        f=next(y['f'] for y in ALL if y['r']==x['r'] and y['n']==x['n'])
        if not f: continue
        n+=1; later=[y for y in ALL if y['r']==x['r'] and y['n']!=x['n'] and x['m']<y['m']<=x['m']+dt.timedelta(days=days) and y['f']&f]; any_+=bool(later)
        fx=[y for y in later if FIX.match(y['t'])]
        if fx: print(f"  {x['r']}#{x['n']} {x['t'][:70]}"); [print(f"       ← #{y['n']} {y['t'][:95]}  〔{', '.join(sorted(p.split('/')[-1] for p in y['f']&f))[:70]}〕") for y in sorted(fx,key=lambda y:y['m'])[:4]]
    print('   有代码的',n,'；两天内又被任何 PR 改到同一文件的',any_)
print('现在，两天内'); pairs(B,2,dt.datetime(2026,12,31,0,10))
print('以前，两天内'); pairs(A,2,dt.datetime(2026,12,25))
