import sys,re,html; sys.path.insert(0,"tools"); import cards
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
mask=lambda s: re.sub(r"[a-z]","x",re.sub(r"[A-Z]","X",re.sub(r"[\u1780-\u17ff]+","ក",s)))
P=[p for p in cards.reader_posts() if (p.get("platform") or "") in cards.PLAT or "bsky.app" in (p.get("link") or "")]
def one(p):
    pl="bluesky" if "bsky.app" in p["link"] else p["platform"]
    raw=[""]
    w,n=cards.original_words(p["link"],pl); return pl,p,w,n
R=list(ThreadPoolExecutor(8).map(one,P)); C=Counter()
for pl,p,w,n in R: C[(pl,"name" if n else "no name","words" if w else "no words")]+=1
for k,v in C.items(): print("PROBE",k,v)
N=Counter(n for *_,n in R if n); print("PROBE different names",len(N),"used more than once",sum(1 for v in N.values() if v>1))
for pl,p,w,n in R:
    if n and (len(n)>32 or N[n]==1): print("PROBE name once",pl,p["id"],len(n),mask(n)[:70])
bad=[(p,w) for pl,p,w,n in R if not n and pl=="facebook"][:14]
for p,w in bad:
    t=cards._og(cards._get(p["link"]),"og:title"); print("PROBE noname",p["id"],"title",mask(t)[:110],"| words",len(w),"| link",re.sub(r"\d{4,}","#",re.sub(r"facebook\.com/([^/]{3})[^/]*",r"facebook.com/\1..",p["link"]))[:70])
