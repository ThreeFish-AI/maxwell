import subprocess,json,concurrent.futures as cf
Q='''query($o:String!,$r:String!,$c:String){repository(owner:$o,name:$r){pullRequests(states:MERGED,first:50,after:$c,orderBy:{field:CREATED_AT,direction:DESC}){pageInfo{hasNextPage endCursor} nodes{number title createdAt mergedAt additions deletions headRefName commits(first:1){totalCount nodes{commit{authoredDate}}} files(first:80){nodes{path additions deletions}}}}}}'''
def one(r):
    out=[]; c=None
    while True:
        a=['gh','api','graphql','-f','query='+Q,'-f','o=ThreeFish-AI','-f','r='+r]+(['-f','c='+c] if c else [])
        d=json.loads(subprocess.run(a,capture_output=True,text=True,check=True).stdout)['data']['repository']['pullRequests']
        out+=d['nodes']
        if not d['pageInfo']['hasNextPage'] or d['nodes'][-1]['createdAt']<'2026-11-28': return r,out
        c=d['pageInfo']['endCursor']
rs=['maxwell','coding-proxy','negentropy','vibe-video','guided-learn','vibe-tts','review-once','rsi','agents.md']
with cf.ThreadPoolExecutor(9) as ex: json.dump({r:[{**n,'files':[[f["path"],f["additions"]+f["deletions"]] for f in (n["files"] or {"nodes":[]})["nodes"]],'first':n['commits']['nodes'][0]['commit']['authoredDate'] if n['commits']['nodes'] else None,'ncommit':n['commits']['totalCount']} for n in o] for r,o in ex.map(one,rs)},open('prlines.json','w'),ensure_ascii=False)
