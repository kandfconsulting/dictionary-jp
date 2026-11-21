#!/usr/bin/env python3
"""LM即答の答えと論拠のページを作る。使い方: python3 build_page.py <config.json> <template.html> <out.html>
config: {service, lp, category, dict, workdir, lmq, dict_status,
         questions:[{id, args:[...], group, title, headline, points:[...], note, calls, chart:{axis, denom, ...}}]}
lmq.py を問いごとに実行し、出力（答え3行・表・根拠）を分解してページに埋め込む。"""
import json,sys,subprocess,re,os
ALLQ={"q1":"関心は伸びているか","q11":"この市場への関心の大きさ","q2":"前の年より伸びている話題","q6":"月ごとの関心の変化","q4":"自社と一緒に気にされていること（検討の段階）","q14":"一緒に調べられる言葉","q7":"買う場所への関心","q15":"利用中の手続き・解約への関心","q3":"競合と比べた注目度","q12":"自社と一緒に持たれている関心（全体）","q5":"AIの答えに自社が出るか","q10":"AIの根拠","q13":"AIの自社・競合の紹介","q16":"悩みから探されるか、ブランドから探されるか","q17":"競合が少ないニーズの言葉","q18":"自社の言葉への関心"}
# 問いの見出しの既定値。答えられる中身を超えない言い方にする（2026-11-21 見直し）。config の title で案件ごとに変えられる（Q14は〇〇を辞書の中心の語に）
TITLES={"q1":"関心は伸びているか、縮んでいるか","q11":"この市場にどれくらい関心があるか","q2":"前の年より伸びている話題は何か","q6":"月ごとに、関心はどう変わるか","q4":"自社の名前と一緒に、何が気にされているか（検討の段階）","q14":"〇〇と一緒に調べられる言葉","q7":"買う場所への関心","q15":"自社の名前と一緒の、利用中の手続き・解約への関心","q3":"競合と比べて、どれくらい注目されているか","q12":"自社はどんなことと一緒に関心を持たれているか（手続きを含む全体）","q5":"GoogleのAIの答えに、自社は出てくるか","q10":"AIは何を根拠に答えているか","q13":"AIは自社と競合をどう紹介しているか","q16":"悩み・ニーズから探されるか、ブランドから探されるか","q17":"競合が少ない、ニーズの言葉はどれか","q18":"自社が使っている言葉は、探されているか"}
# グラフの既定値。index=True は最も大きい項目を100とした指数で描く（実際の数値は根拠の表に）
CHART={"q1":{"axis":"縦軸：関心の大きさ（2年間で最も多い月＝100）","index":True,"denom":"月ごとに前の年（薄い棒）と今年（濃い棒）で比べた。"},
"q6":{"axis":"縦軸：関心の大きさ（12ヶ月の平均＝100）"},
"q2":{"axis":"横軸：関心の伸び（最も伸びた話題＝100）","index":True,"delta":True},
"q3":{"axis":"横軸：注目度（最も大きいブランド＝100）","index":True},
"q4":{"axis":"横軸：関心の大きさ（最も大きい不安＝100）","index":True},
"q7":{"axis":"横軸：関心の大きさ（最も大きい買う場所＝100）","index":True,"labels":{"売っている場所を探す":"近くで売っている店"}},
"q10":{"axis":"横軸：引用の多さ（最も多い種類＝100）","col":"件数","index":True},
"q11":{"axis":"横軸：関心の大きさ（最も大きいテーマ＝100）","index":True},
"q12":{"axis":"横軸：関心の大きさ（最も大きい内容＝100）","index":True,"exclude":["ブランド名・商品名だけ","その他"]},
"q14":{"axis":"横軸：使われる多さ（最も多い言葉＝100）","index":True},
"q15":{"axis":"横軸：関心の大きさ（大きい方＝100）","index":True},
"q5":{"axis":"横軸：名前が出た場面の数（30場面中）","unit":"場面","max":30,"sort":True},
"q13":{"axis":""},
"q16":{"axis":"横軸：関心の大きさ（最も大きい探し方＝100）","index":True},
"q17":{"axis":"横軸：ブランド名と一緒に使われない割合（％）","col":"使われない割合","unit":"％","max":100,"sort":True},
"q18":{"axis":"横軸：カテゴリと一緒の関心の大きさ（最も大きい言葉＝100）","index":True}}
CALLS={"q2":"intent_finder＋keyword_info","q5":"ai_overview","q7":"keyword_info（買う場所の語）","q8":"keyword_info（all）","q9":"keyword_info（all。Q8と共用）","q10":"なし（Q5の結果を使用）","q13":"なし（Q5の結果を使用）","q16":"なし（保存した検索数と関連語の検索数）","q17":"なし（保存した検索数と関連語の一覧）","q18":"keyword_info（LPの言葉×カテゴリ語・自社名）"}
cfg=json.load(open(sys.argv[1]))
DICT=json.load(open(cfg['dict']))
AUTO={'q2','q11'}
def strip(s): return s.replace('**','')
def auto_labels(words):
    """検索語から、カテゴリ語・起点語を外した名前を作る（例：「亜鉛 鉄分サプリ」→「亜鉛」）。外すと空になる語は「〇〇そのもの」。
    あくまで下書き。辞書の page.labels・page.<問い>.merge で日常語の名前やテーマに直す。"""
    cat=sorted(set(DICT.get('seeds',[])+DICT.get('category_terms',[])),key=lambda x:-len(x.replace(' ','')))
    keep=DICT.get('keep_terms',[])
    names=sorted({n:k for k,b in DICT.get('brands',{}).items() for n in b.get('names',[])+[k]}.items(),key=lambda x:-len(x[0]))
    brx=re.compile('|'.join(' ?'.join(map(re.escape,n.replace(' ',''))) for n,_ in names),re.I) if names else None
    bmap={n.replace(' ','').lower():k for n,k in names}
    out={}
    for w in words:
        t=w
        for i,kt in enumerate(keep): t=re.sub(' ?'.join(map(re.escape,kt.replace(' ',''))),f' @{i}@ ',t)
        for c in cat:
            c=c.replace(' ','')
            if c: t=re.sub(' ?'.join(map(re.escape,c)),' ',t,flags=re.I)
        for i,kt in enumerate(keep): t=t.replace(f'@{i}@',kt)
        if brx: t=brx.sub(lambda m:' '+bmap.get(m.group(0).replace(' ','').lower(),m.group(0))+' ',t)
        t=' '.join(re.sub(r'^の(?=\S)','',x) for x in t.split())
        t=re.sub(r'gpu','GPU',t)
        out[w]=t if t else re.sub(r'gpu','GPU',w.replace(' ',''))+'そのもの'
    return out
def run(args):
    env=dict(os.environ,LMQ_DICT=cfg['dict'])
    r=subprocess.run(['python3','-I',cfg['lmq']]+args,cwd=cfg['workdir'],env=env,capture_output=True,text=True)
    if r.returncode: raise SystemExit(r.stderr)
    return r.stdout
def cells(line): return [c.strip() for c in line.strip().strip('|').split('|')]
def parse(md):
    out={'title':'','bullets':[],'tables':[],'notes':[],'evidence':''}
    ev=re.search(r'<details><summary>根拠</summary>\s*(.*?)\s*</details>',md,re.S)
    if ev: out['evidence']=ev.group(1).strip(); md=md[:ev.start()]
    lines=md.split('\n'); i=0
    while i<len(lines):
        l=lines[i]
        if l.startswith('## '): out['title']=l[3:].strip()
        elif l.startswith('- ') and not out['tables']: out['bullets'].append(l[2:].strip())
        elif l.startswith('|') and i+1<len(lines) and re.match(r'^\|[-:| ]+\|$',lines[i+1].strip()):
            h=cells(l); rows=[]; i+=2
            while i<len(lines) and lines[i].startswith('|'): rows.append(cells(lines[i])); i+=1
            out['tables'].append({'header':h,'rows':rows}); continue
        elif l.strip(): out['notes'].append(l.strip())
        i+=1
    return out
items=[]
for q in cfg['questions']:
    p=parse(run([q['id']]+q.get('args',[])))
    p.update({k:q[k] for k in ('id','headline','points','note','group') if k in q})
    p['title']=q.get('title') or TITLES.get(q['id'],p['title'])
    p['calls']=q.get('calls') or CALLS.get(q['id'],'なし（辞書に保存した検索数）')
    page=DICT.get('page',{})   # 辞書に持たせたグラフの項目名・テーマ（カテゴリごとに使い回す）
    p['chart']=dict(CHART.get(q['id'],{}),**page.get(q['id'],{}),**q.get('chart',{}))
    if q['id'] in AUTO and p['tables']:   # 検索語がそのまま項目名になる問いは、カテゴリ語を外した日常語の名前を自動で付ける
        raws=[strip(r[0]) for r in p['tables'][0]['rows']]
        lab=dict(auto_labels(raws),**page.get('labels',{}),**p['chart'].get('labels',{}))
        if 'merge' not in p['chart']:   # 同じ名前になった言い換えは1つにまとめる
            m={}
            for w in raws: m.setdefault(lab[w],[]).append(w)
            p['chart']['merge']=m
        p['chart']['labels']=lab
    items.append(p)
d=DICT
rep={k:cfg.get(k,'') for k in ('service','lp','category','dict_status')}
rep['all_questions']=ALLQ; rep['na']=cfg.get('na',[]); rep['data_date']=d.get('cache',{}).get('fetched','')
rep['items']=items
s=json.dumps(rep,ensure_ascii=False).replace('</','<\\/')
t=open(sys.argv[2]).read()
open(sys.argv[3],'w').write(t.replace('__TITLE__',rep['service']+'｜お客さまの関心レポート').replace('__DATA__',s))
print(len(items),'問 →',sys.argv[3])
