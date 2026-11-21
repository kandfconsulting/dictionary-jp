import json,collections,re,sys
D='/home/claude/dictionary-jp/categories/pet-insurance/data'
def n(s): return s.lower().replace(' ','').replace('　','')
def v(x):
    mv=x.get('monthly_volume') or []; return sum(m['total'] for m in mv[-12:])/12 if mv else (x.get('ads_metrics',{}).get('volume_avg') or 0)
def pv(x):
    mv=x.get('monthly_volume') or []; return sum(m['total'] for m in mv[-24:-12])/12 if len(mv)>=24 else None
def dedupe(rs):
    seen=set(); out=[]
    for x in sorted(rs,key=lambda x:-v(x)):
        k=tuple(m['total'] for m in x.get('monthly_volume',[])[-24:]) or (x['keyword'],)
        if k in seen and v(x)>=30: continue
        seen.add(k); out.append(x)
    return out
d=json.load(open(f'{D}/needs_vol_2026-11.json')); d=d['data'] if isinstance(d,dict) else d
N=dedupe(d)
# 悩みのまとまり（上から順に1つだけ）
T=[('払えない・高額への不安',['払えない','払えない','諦める','高額','100万','ローン','分割','クラウド','クラファン','支援','補助']),
   ('医療費の税金・書類',['医療費控除','確定申告','確定申告','領収書','診断書','カルテ','紹介状']),
   ('動物病院は高いのでは',['高い','ボッタクリ','薬だけ','飼い主だけ']),
   ('費用の相場を知りたい',['相場','平均','一覧','いくら','目安','初診料','再診料','生涯','推移']),
   ('予防・健康管理の費用',['ワクチン','狂犬病','健康診断','避妊','マイクロ','歯石','ノミ','マダニ','抗体']),
   ('保護した猫・野良猫の費用',['保護','野良','捨て','拾っ']),
   ('検査・入院・夜間の費用',['レントゲン','ct','mri','血液検査','検査','エコー','超音波','入院','点滴','夜間','往診','酸素室','放射線','セカンドオピニオン','大学']),
   ('病気・けがごとの治療費',['治療費','手術','費用','病院代','治療 費']),
   ('症状・病気そのもの',[''])]
def typ(k):
    w=n(k)
    for name,ts in T:
        if any(n(t) in w for t in ts): return name
G=collections.defaultdict(list)
for x in N: G[typ(x['keyword'])].append(x)
# カテゴリ側（ペット保険）の関心：保存済みの検索数
cat=[]
for f in ['cache_2026-11.json','q2_2026-11.json']:
    j=json.load(open(f'{D}/{f}')); cat+=(j['records'] if isinstance(j,dict) and 'records' in j else j)
cat={x['keyword']:x for x in cat}.values(); CAT=dedupe(list(cat))
catV=sum(v(x) for x in CAT); catP=sum(pv(x) or 0 for x in CAT)
# 経路：ペット保険の前に出る語
P=json.load(open(f'{D}/path_2026-11.json'))
pre=collections.Counter()
for p in P:
    if 'ペット保険' in p and p.index('ペット保険')>0:
        for w in p[:p.index('ペット保険')]: pre[typ(w) if '保険' not in w else '（保険の語）']+=1
inpath=collections.Counter()
for p in P:
    for w in p:
        if '保険' not in w: inpath[typ(w)]+=1
rows=[]
for name,_ in T:
    L=G.get(name,[]); a=sum(v(x) for x in L); b=sum(pv(x) or 0 for x in L)
    rows.append(dict(name=name,vol=a,prev=b,yoy=(a/b-1)*100 if b else None,n=len(L),path=inpath.get(name,0),
        top=[x['keyword'] for x in sorted(L,key=lambda x:-v(x))[:4]]))
rows.sort(key=lambda r:-r['vol'])
needV=sum(r['vol'] for r in rows); needP=sum(r['prev'] for r in rows)
out=dict(rows=rows,needV=needV,needP=needP,catV=catV,catP=catP,pre=pre.most_common(),npaths=len(P),
         npre=sum(1 for p in P if 'ペット保険' in p and p.index('ペット保険')>0))
json.dump(out,open('/home/claude/dictionary-jp/work/consumer-market/result.json','w'),ensure_ascii=False,indent=1)
print('悩みの側 月',round(needV),'前年',round(needP),' ペット保険の側 月',round(catV),'前年',round(catP))
print('経路',len(P),'本、ペット保険の前に語がある経路',out['npre'], 'pre types',pre.most_common())
for r in rows: print(f"{r['name']}: {round(r['vol'])} 前年比{r['yoy'] and round(r['yoy'])}% 語{r['n']} 経路に出た回数{r['path']} {r['top']}")
