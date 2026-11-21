import json,collections
D='categories/pet-insurance/data'
def n(s): return s.lower().replace(' ','').replace('　','')
d=json.load(open('categories/pet-insurance/dict.json'))
B={k:{n(x) for x in [k]+b.get('names',[]) if len(n(x))>=2} for k,b in d['brands'].items()}
topics=[('手続き（請求・ログイン・解約など）',d['after']+[t for ts in d['retention'].values() for t in ts]),]
topics+=[(k,ts) for k,ts in d['anxiety'].items()]
topics+=[('選ぶ条件：'+k,ts) for k,ts in d['choice_conditions'].items()]
topics+=[('比べる（おすすめ・比較）',d.get('product_search',[]))]
stop={n(x) for x in d['category_terms']+d['product_names']+['ペット','保険','犬','猫','ねこ','いぬ','損保','少短','株式会社']}
def topic(w,ns):
    t=n(w)
    for k,ts in topics:
        if any(n(x) in t for x in ts if len(n(x))>=2): return k
    r=t
    for b in sorted(ns,key=len,reverse=True): r=r.replace(b,'')
    for s in sorted(stop,key=len,reverse=True): r=r.replace(s,'')
    return '名前だけ' if len(r)<=1 else 'その他'
L=json.load(open(f'{D}/intent1000_2026-11.json'))
recs={}
for f in ['cache_2026-11.json','q2_2026-11.json','q7_2026-11.json']:
    j=json.load(open(f'{D}/{f}')); rs=j['records'] if isinstance(j,dict) and 'records' in j else j
    for x in rs: recs.setdefault(x['keyword'],x)
def v(x):
    mv=x.get('monthly_volume') or []; return sum(m['total'] for m in mv[-12:])/12 if mv else 0
show=['PS保険','アニコム','アイペット','FPC','楽天','SBIプリズム少短']
M={};O={}
for k in show:
    ns=B[k]; lw=[w for w in L if any(b in n(w) for b in ns)]
    c=collections.Counter(topic(w,ns) for w in lw); M[k]=(len(lw),c)
    O[k]=collections.defaultdict(list)
    for w in lw: O[k][topic(w,ns)].append(w)
alltopics=[t for t,_ in topics]+['名前だけ','その他']
print('関連語の一覧（1,000語）で、名前と一緒の語の内訳（％、語の数で数える）')
print('話題'.ljust(28),' '.join(f'{k[:6]:>8}' for k in show))
for t in alltopics:
    if not any(M[k][1].get(t) for k in show): continue
    print(t[:26].ljust(28),' '.join(f'{(M[k][1].get(t,0)/M[k][0]*100 if M[k][0] else 0):8.0f}' for k in show))
print('語の数'.ljust(28),' '.join(f'{M[k][0]:8d}' for k in show))
for k in show:
    print('\n',k,{t:O[k][t][:3] for t in O[k] if t not in ('名前だけ',)})
