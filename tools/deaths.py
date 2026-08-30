import pickle, sys
def load(p): return pickle.load(open(p,"rb"))
def report(path, seed):
    rows=load(path)
    out=[]
    for i in range(1,len(rows)):
        pp=[o for o in rows[i-1]["objects"] if o[0]=="Player"]
        cp=[o for o in rows[i]["objects"] if o[0]=="Player"]
        if pp and not cp:
            # walk back to last frame where world moved
            j=i-1
            while j>1:
                a=[(o[0],o[1],o[2]) for o in rows[j]["objects"] if o[0]!="PlayerScore"]
                b=[(o[0],o[1],o[2]) for o in rows[j-1]["objects"] if o[0]!="PlayerScore"]
                if a!=b: break
                j-=1
            r=rows[j]
            p=[o for o in r["objects"] if o[0]=="Player"][0]
            ents=[o for o in r["objects"] if o[0] in ("Shark","Submarine","EnemyMissile")]
            rel=sorted(((round(o[1]-p[1]),round(o[2]-p[2]),o[0]) for o in ents), key=lambda t:abs(t[0])+abs(t[1]))[:3]
            cd=sum(1 for o in r["objects"] if o[0]=="CollectedDiver")
            ox=[o[6] for o in r["objects"] if o[0]=="OxygenBar"]
            out.append((seed, r["step"], r["action"], (p[1],p[2]), "cd",cd,"ox",ox[0] if ox else 0, rel))
    return out
for s in sys.argv[2:]:
    for a in report(sys.argv[1]+"/l%s.pkl"%s, int(s)): print(a)
