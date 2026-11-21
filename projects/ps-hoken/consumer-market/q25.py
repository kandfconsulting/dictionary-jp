import json,collections
D='categories/pet-insurance/data'
def n(s): return s.lower().replace(' ','').replace('　','')
d=json.load(open('categories/pet-insurance/dict.json'))
B={k:{n(x) for x in [k]+b.get('names',[]) if len(n(x))>=2} for k,b in d['brands'].items()}
C=[('病気・けがの治療（歯・ヘルニア・がん・手術・通院など）',['歯','ヘルニア','パテラ','がん','癌','腫瘍','手術','通院','入院','アレルギー','慢性','骨折','皮膚','fip','治療']),
   ('高齢・持病があっても入れるか',['シニア','高齢','何歳','歳まで','歳以上','老犬','老猫','病気になってから','持病','告知']),
   ('犬・猫以外のペット',['うさぎ','ハムスター','鳥','インコ','フェレット','チンチラ','爬虫類','小動物']),
   ('毎月の負担（保険料・値上がり・免責）',['料金','保険料','月額','月々','値上がり','上がる','免責','安い','いくら']),
   ('もしものとき（死亡・対象外）',['死亡','対象外','おりない','出ない'])]
L=json.load(open(f'{D}/intent1000_2026-11.json')); P=json.load(open(f'{D}/path_2026-11.json'))
W=list(dict.fromkeys(L+[w for p in P for w in p]+json.load(open(f'{D}/needs_intent_2026-11.json'))))
res={}
for name,ts in C:
    hit=[w for w in W if any(n(t) in n(w) for t in ts)]
    cnt=collections.Counter(); ex=collections.defaultdict(list)
    for w in hit:
        bs=[k for k,ns in B.items() if any(b in n(w) for b in ns)]
        for k in bs: cnt[k]+=1; ex[k].append(w)
    nob=sum(1 for w in hit if not any(any(b in n(w) for b in ns) for ns in B.values()))
    res[name]=dict(total=len(hit),nobrand=nob,brands=cnt.most_common(),ex={k:ex[k][:3] for k in ex})
    print(f'\n{name}: 語{len(hit)} ブランドなし{nob} ',cnt.most_common(8))
    print('  PS保険:',ex.get('PS保険',[])[:3])
json.dump(res,open('work/consumer-market/q25.json','w'),ensure_ascii=False,indent=1)
