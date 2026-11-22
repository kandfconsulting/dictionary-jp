#!/usr/bin/env python3
"""LM即答15問の処理。使い方: [LMQ_DICT=<辞書.json>] python3 -I lmq.py <問い> <引数...>
<file> に cache と書くと辞書に保存した検索数を使う（問い合わせ0回）。
q1 <keyword_info> <カテゴリ語>            q2 <keyword_info> [最低検索数=100]
q3 <keyword_info> <自社表示名> <spec>      q4 <keyword_info(ads_metrics)> <intent_list> [除外語|...]
q5 <ai_overview> <自社名|別名> <URLの先頭> <競合名|別名;...>
q6 <keyword_info> [語|語...]  q7 <keyword_info(ads_metrics)>  q8/q9 <keyword_info(all)> [語数=30]
q10/q13 <ai_overview>  q11 <keyword_info> [intent_list]  q12/q15 <keyword_info>  q14 <keyword_info> [...]
q17 <keyword_info（各社の名前の関連語）> [比べる最低回数=1000]  q18 <path_finder（自社の名前）>  q19 <path_finder（カテゴリ語）> [載せる最低本数=3]  q20/q21 <関連語リスト> <keyword_info|keyword_info...>
q16 <path_finder（自社の名前）|...>  q22/q23 <path_finder（カテゴリ語）|...>  q24 <path_finder（カテゴリ語）|...> [載せる最低本数=5]
q25 <path_finder（カテゴリ語）|...> <keyword_info|...>  q26 <関連語リスト> <keyword_info|...> <path_finder（カテゴリ語）|...>
補助: filter combos spec rivals store-words cache-words build-cache
結果は Markdown（問い→答え3行→表→根拠）で標準出力に出す。"""
import json,sys,re,collections,os
DICT=json.load(open(os.environ['LMQ_DICT'])) if os.environ.get('LMQ_DICT') else None
def load(p):
    global USED_CACHE
    if p=='cache':   # 辞書に保存した検索数を使う（問い合わせ0回）
        USED_CACHE=True; return DICT['cache']['records']
    d=json.load(open(p)); return d['data'] if isinstance(d,dict) and 'data' in d else d
def f(n): return f"{round(n):,}"
def yoy(mv):
    t=[m['total'] for m in mv][-24:]
    if len(t)<24: return None,None,t
    a,b=sum(t[:12])/12,sum(t[12:])/12
    return b,(b/a-1)*100 if a else None,t
def pct(x):
    if x is None: return '―'
    x=round(x); return '±0％' if x==0 else f"{'+' if x>0 else ''}{x}％"
def head(q): print(f"## {q}\n")
USED_CACHE=False
def foot(src):
    if USED_CACHE: src+=f"（検索数は辞書に保存した {DICT['cache']['fetched']} 時点の値。問い合わせなし）"
    print(f"\n<details><summary>根拠</summary>\n\n{src}\n</details>\n")

def q1(p,kw):
    d={x['keyword']:x for x in load(p) if x.get('monthly_volume')}
    if kw not in d:   # 指定の語がなければ、辞書の起点語のうち最も大きい語を使う（別の語に黙って置き換えない）
        cand=[w for w in (DICT['seeds'] if DICT else []) if w in d] or list(d)
        kw=max(cand,key=lambda w:yoy(d[w]['monthly_volume'])[0] or 0)
    x=d[kw]
    mv=x['monthly_volume']; b,r,t=yoy(mv); months=[m['month'] for m in mv][-24:]
    last=t[12:]; mx=max(last); mn=min(last)
    avg=sum(last)/12
    peak=[str(int(months[12+i][5:]))+'月' for i,v in enumerate(last) if v>avg]
    low=[str(int(months[12+i][5:]))+'月' for i,v in enumerate(last) if v==mn]
    head("市場は伸びているか、縮んでいるか")
    trend='伸びている' if r and r>5 else '縮んでいる' if r and r<-5 else 'ほぼ横ばい'
    print(f"- 「{x['keyword']}」の検索は直近12ヶ月で月平均{f(b)}回。前の12ヶ月と比べて{pct(r)}で、{trend}。")
    print(f"- 平均より多い月は{'・'.join(peak)}。最も多い月は{f(mx)}回、最も少ない月は{f(mn)}回で、差は{mx/mn:.1f}倍。")
    print(f"- 直近月（{months[-1]}）は{f(t[-1])}回、前年同月は{f(t[-13])}回（{pct((t[-1]/t[-13]-1)*100 if t[-13] else None)}）。\n")
    print("| 月 | "+" | ".join(m[2:] for m in months[12:])+" |\n|"+"---|"*13)
    print("| 回数 | "+" | ".join(f(v) for v in last)+" |")
    print("| 前の年（同じ月） | "+" | ".join(f(v) for v in t[:12])+" |")   # 昨年度の同じ月と並べて比べる
    foot(f"keyword_info（月次）・語「{x['keyword']}」・前年の12ヶ月: "+", ".join(f(v) for v in t[:12]))

def q2(p,minv=100):
    rows=[]; seen=set(); noise=0
    ex=DICT['exclude'] if DICT else []
    for x in load(p):
        if any(e in x['keyword'].lower() for e in ex): noise+=1; continue
        b,r,t=yoy(x.get('monthly_volume',[]))
        key=tuple(t)
        if key in seen: continue   # 同じ推移の言い換え（表記ゆれ）は1つにまとめる
        seen.add(key)
        if b and r is not None and b>=minv: rows.append((x['keyword'],b,r,sum(t[:12])/12))
    up=sorted([r for r in rows if r[2]>0],key=lambda r:-(r[1]-r[3]))[:10]
    head("新しく伸びている話題は何か")
    print(f"- 月平均{minv}回以上の{len(rows)}語のうち、前年より増えたのは{sum(1 for r in rows if r[2]>0)}語。")
    if up: print(f"- 増えた回数が最も大きいのは「{up[0][0]}」（月{f(up[0][3])}回→{f(up[0][1])}回）。")
    print("- 下の表は、増えた回数の大きい順の上位10語。\n")
    print("| 語 | 前の12ヶ月 | 直近12ヶ月 | 増減 |\n|---|---:|---:|---:|")
    for k,b,r,a in up: print(f"| {k} | {f(a)} | {f(b)} | {pct(r)} |")
    foot("intent_finder（関連語）→ keyword_info（月次）。月平均は直近12ヶ月と、その前の12ヶ月の平均。"+(f"カテゴリ辞書「{DICT['category']}」で別ジャンルの語{noise}語を除いた。" if DICT else ""))

def q3(p,own,spec):
    d={x['keyword']:x for x in load(p)}; own=own.split(',')
    rows=[]
    for part in spec.split(';'):
        name,ws=part.split('='); ws=ws.split('|')
        b=sum((yoy(d[w]['monthly_volume'])[0] or 0) for w in ws if w in d)
        a=sum(sum([m['total'] for m in d[w]['monthly_volume']][-24:-12])/12 for w in ws if w in d)
        rows.append((name,b,(b/a-1)*100 if a else None,[w for w in ws if w in d],name in own))
    rows.sort(key=lambda r:-r[1]); tot=sum(r[1] for r in rows)
    head("競合ブランドはどれくらい探されているか")
    o=[r for r in rows if r[4]]
    print(f"- 最も探されているのは{rows[0][0]}（月{f(rows[0][1])}回、全体の{rows[0][1]/tot*100:.0f}％）。")
    if o: print(f"- 自社（{o[0][0]}）は{rows.index(o[0])+1}位で月{f(o[0][1])}回、全体の{o[0][1]/tot*100:.0f}％。前年比{pct(o[0][2])}。")
    gm=max(round(r[2]) for r in rows if r[2] is not None); g=[r[0] for r in rows if r[2] is not None and round(r[2])==gm]
    print(f"- 最も伸びているのは{'と'.join(g)}（前年比{pct(gm)}）。\n")
    print("| ブランド | 月平均（直近12ヶ月） | 割合 | 前年比 |\n|---|---:|---:|---:|")
    for n,b,r,ws,isown in rows: print(f"| {'**'+n+'**' if isown else n} | {f(b)} | {b/tot*100:.0f}％ | {pct(r)} |")
    foot("keyword_info（月次）。数えた語: "+" ／ ".join(f"{n}＝{'・'.join(ws)}" for n,b,r,ws,i in rows)+"。割合は表のブランドの合計に対する割合（シェア・オブ・サーチ）。")

ANX={
 "安全性（危険・副作用・体に合うか）":["危険","副作用","安全","下痢","便秘","腹痛","吐き気","怪しくない","飲み合わせ","アレルギー","添加物","体に悪い","発がん"],
 "効果への疑い":["効果なし","効果 なし","効かない","効果ない","効果 ない","意味ない","意味 ない","嘘","うそ"],
 "会社・商品が信用できるか":["怪しい","詐欺","評判","口コミ","くちこみ","レビュー","知恵袋","悪い","最悪","やばい"],
 "定期購入・解約できるか（購入前）":["解約できない","解約 できない","定期縛り","縛り","やめられない","違約金","キャンセル料","定期"],
 "値段・お得さ":["値段","価格","最安","安く","初回","クーポン","割引","送料","高い"],
 "効果・使い方の確認":["効果","いつから","飲み方","使い方","量","何歳","子供","子ども"],
}
AFTER=["ログイン","マイページ","電話","問い合わせ","届かない","スキップ","休止","住所変更","支払い方法変更","解約"]
def q4(pk,pi,excl=''):
    global ANX,AFTER
    if DICT: ANX=DICT['anxiety']; AFTER=DICT['after']; excl='|'.join([e for e in excl.split('|') if e]+DICT['own_products']['exclude'])
    raw=load(pk); v={}; seen=set(); dup=0
    for x in raw:   # 検索数・累計・CPCが同じ語は言い換え（表記ゆれ）とみなし、1つだけ数える
        m=x['ads_metrics']; key=(m.get('volume_avg'),m.get('volume_total'),m.get('cpc'),m.get('competition_index'))
        if key in seen and m.get('volume_avg',0)>=30: dup+=1; continue
        seen.add(key); v[x['keyword']]=m.get('volume_avg',0)
    ex=[e for e in excl.split('|') if e]
    kws=[w for w in dict.fromkeys([w for w in load(pi) if w in v]+list(v)) if not any(e in w for e in ex)]
    if DICT and DICT.get('anxiety_level')!='category':   # 不安の分類は自社ブランド名を含む語だけに使う（確認シートで決定）。BtoBなどブランド検索が少ないカテゴリは anxiety_level=category でカテゴリ全体を見る
        own=[b for b in DICT['brands'].values() if b.get('own')][0]
        kws=[w for w in kws if any(n in w for n in own['names'])]
    def nos(x): return x.replace(' ','').replace('　','')
    if DICT and DICT.get('product_names'):   # 商品名だけでできた語はブランド名だけの語として数えない
        pn=sorted(DICT['product_names'],key=len,reverse=True)
        def rest(w):
            t=w
            for p in pn: t=t.replace(p,' ')
            return t.strip()
        brand=[w for w in kws if rest(w)=='']
    else:
        brand=[w for w in kws if len(w.replace(' ',''))<=8 and not any(k in w for ws in ANX.values() for k in ws) and not any(a in w for a in AFTER) and ' ' not in w.strip()]
    kws=[w for w in kws if w not in brand]
    hit={k:[] for k in ANX}; after=[]; other=[]
    for w in kws:
        if "定期購入・解約できるか（購入前）" in ANX and any(x in w for x in ANX["定期購入・解約できるか（購入前）"]): hit["定期購入・解約できるか（購入前）"].append(w); continue
        if any(a in w for a in AFTER): after.append(w); continue
        for k,ws in ANX.items():
            if any(nos(x) in nos(w) for x in ws): hit[k].append(w); break   # 上から順に1つだけに入れる（空白の有無は区別しない）
        else: other.append(w)
    rows=sorted([(k,sum(v.get(w,0) for w in L),sorted(L,key=lambda w:-v.get(w,0))) for k,L in hit.items()],key=lambda r:-r[1])
    tot=sum(r[1] for r in rows)
    head("買う前に何が不安か")
    print(f"- 購入前の確認で最も多いのは「{rows[0][0]}」（月{f(rows[0][1])}回、確認の{rows[0][1]/tot*100:.0f}％）。")
    print(f"- 次いで「{rows[1][0]}」（{f(rows[1][1])}回）、「{rows[2][0]}」（{f(rows[2][1])}回）。")
    if after: print(f"- ログイン・電話など購入後の手続きの語（{len(after)}語、月{f(sum(v.get(w,0) for w in after))}回）は利用中の人の検索として除いた。")
    print()
    print("| 不安 | 月の回数 | 主な語 |\n|---|---:|---|")
    for k,n,L in rows: print(f"| {k} | {f(n)} | {' ／ '.join(f'{w}（{f(v.get(w,0))}）' for w in L[:3]) or '―'} |")
    if brand or dup: print(f"\n数えていない語：ブランド名だけの語{('（'+'、'.join(brand)+'）') if brand else ''}、同じ数字の言い換え{dup}語。")
    if other: print(f"\n辞書に当てはまらなかった語：{len(other)}語、月{f(sum(v.get(w,0) for w in other))}回（多い順に {'、'.join(sorted(other,key=lambda w:-v.get(w,0))[:8])}）")
    foot("intent_finder（ブランド名を含む語）＋ブランド名×不安の語の組み合わせ → keyword_info。1語は辞書の上の項目から順に1つだけに数える。除外した語: "+('、'.join(ex) or 'なし')+"。除いた購入後の語: "+"、".join(after[:15]))

def q5(p,own,dom,rivals):
    items=load(p); own=own.split('|'); riv=[r.split('|') for r in rivals.split(';') if r.strip()]
    def txt(it):
        s=json.dumps(it.get('data',{}),ensure_ascii=False); return s
    n=len(items); men=0; cite=0; rm=collections.Counter(); doms=collections.Counter(); ex=[]
    for it in items:
        s=txt(it); d=it.get('data') or {}; blocks=d if isinstance(d,list) else [d]; refs=[]
        for blk in blocks:   # 引用の判定は引用元カード（references）のURLだけで行う。本文内のリンクは使わない
            if not isinstance(blk,dict): continue
            refs+=[r.get('url','') for r in blk.get('references',[])]
        for u in refs:
            m=re.match(r'https?://([^/]+)',u or '')
            if m and 'google.' not in m.group(1): doms[m.group(1).replace('www.','')]+=1   # Googleの内部リンクは数えない
        if any(o in s for o in own): men+=1; ex.append(it['keyword'])
        if any(dom in (u or '') for u in refs): cite+=1
        for r in riv:
            if any(a in s for a in r): rm[r[0]]+=1
    head("AIの回答で自社は出てくるか")
    print(f"- AIの回答（AI Overview）が出た{n}語のうち、自社名が出たのは{men}語、自社サイトが引用元カードに出たのは{cite}語。")
    if rm: t=rm.most_common(1)[0]; print(f"- 競合で最も名前が出たのは{t[0]}（{t[1]}語）。")
    elif not riv: print("- 競合の名前は辞書に登録されていないため数えていない。")
    print(f"- 引用が最も多いサイトは{doms.most_common(1)[0][0]}（{doms.most_common(1)[0][1]}回）。\n" if doms else "")
    print("| 対象 | 名前が出た語の数 |\n|---|---:|")
    print(f"| **自社（{own[0]}）** | {men} |")
    for r in riv: print(f"| {r[0]} | {rm.get(r[0],0)} |")
    print("\n| よく引用されるサイト | 回数 |\n|---|---:|")
    for d,c in doms.most_common(5): print(f"| {d} | {c} |")
    foot(f"ai_overview（保存済みの検索結果。取得日は語ごとに異なる）。自社名が出た語: {'、'.join(ex[:10]) or 'なし'}")


# ---- 追加5問（Q6〜Q10） ----
STORE={"Amazon":["amazon","アマゾン"],"楽天":["楽天"],"Yahoo!ショッピング":["yahoo","ヤフー"],"ドラッグストア":["ドラッグストア","ドラックストア","ドラッグ ストア","マツキヨ","マツモトキヨシ","ウエルシア","スギ薬局","スギ 薬局","ツルハ","サンドラッグ","ココカラ"],"コンビニ":["コンビニ","セブン","ローソン","ファミマ"],"ディスカウント・量販":["ドンキ","コストコ","イオン","西松屋","しまむら"],"100円ショップ":["ダイソー","セリア","100均"],"公式サイト・通販":["公式","通販","オンライン"],"売っている場所を探す":["どこで売","どこに売","売ってる","売ってない","販売店","店舗","市販"]}
def q6(p,words=''):
    recs=load(p); d={x['keyword']:x for x in recs}
    ws=[w for w in (words.split('|') if words else (DICT['seeds'] if DICT else list(d))) if w in d and d[w].get('monthly_volume')]
    seen=set(); tot=[0]*12; months=None; used=[]
    for w in ws:
        mv=d[w]['monthly_volume'][-12:]; key=tuple(m['total'] for m in mv)
        if key in seen: continue
        seen.add(key); used.append(w); months=[m['month'] for m in mv]
        for i,m in enumerate(mv): tot[i]+=m['total']
    avg=sum(tot)/12; idx=[t/avg*100 for t in tot]
    order=sorted(range(12),key=lambda i:-idx[i]); mon=lambda i:str(int(months[i][5:]))+'月'
    high=[i for i in range(12) if idx[i]>=110]; low=[i for i in range(12) if idx[i]<=90]
    head("いつ需要が高まり、いつ伝えるべきか")
    print(f"- 最も探される月は{mon(order[0])}（平均の{idx[order[0]]:.0f}）、最も少ない月は{mon(order[-1])}（平均の{idx[order[-1]]:.0f}）。")
    print(f"- 平均より1割以上多い月：{'・'.join(mon(i) for i in high) or 'なし'}。1割以上少ない月：{'・'.join(mon(i) for i in low) or 'なし'}。")
    first=[i for i in high if (i-1)%12 not in high]
    print(f"- 検索が増え始める月の前月（{'・'.join(mon((i-1)%12) for i in first) or '―'}）から伝え始めると、山に間に合う。\n" if high else "- 季節による山ははっきりしない。時期より内容で差をつける。\n")
    print("| 月 | "+" | ".join(m[2:] for m in months)+" |\n|"+"---|"*13)
    print("| 平均=100 | "+" | ".join(f"{v:.0f}" for v in idx)+" |")
    foot(f"keyword_info（月次）。直近12ヶ月、{len(used)}語の合計（同じ推移の言い換えは1つに）: "+"、".join(used))
def store_words(pi):
    ws=load(pi); ex=DICT['exclude'] if DICT else []
    print(json.dumps([w for w in ws if any(t in w.lower() for ts in STORE.values() for t in ts) and not any(e in w.lower() for e in ex)][:300],ensure_ascii=False))
def q7(pk):
    v={}; seen=set()
    for x in load(pk):
        m=x.get('ads_metrics',{}); key=(m.get('volume_avg'),m.get('volume_total'),m.get('cpc'))
        if key in seen: continue
        seen.add(key); v[x['keyword']]=m.get('volume_avg',0)
    ex=(DICT['exclude']+DICT.get('q7_exclude',[])) if DICT else []
    ST=(DICT.get('stores') if DICT else None) or STORE   # カテゴリごとの買う場所（例：保険の代理店・保険ショップ）は辞書の stores で置き換える
    hit={k:[] for k in ST}
    for w,n in v.items():
        if any(e in w.lower() for e in ex) or '容器' in w: continue   # 詰め替え容器など、商品の買い場所でない語は除く
        for k,ts in ST.items():
            if any(t in w.lower() for t in ts): hit[k].append((w,n)); break
    rows=sorted([(k,sum(n for _,n in L),sorted(L,key=lambda t:-t[1])) for k,L in hit.items() if L],key=lambda r:-r[1]); tot=sum(r[1] for r in rows) or 1
    head("どこで買おうとしているか")
    if not rows:
        print("- 買う場所（店・通販サイト）を含む検索は見つからなかった。")
        print("- BtoBや高額商品では、店ではなく販売会社・相談先（税理士など）を通じて買うため、この問いは当てはまらないことが多い。")
        print("- 代わりに、AIの回答の引用元（Q10）で、どの会社のサイトが情報源になっているかを見る。")
        foot("intent_finder（カテゴリの関連語）に買う場所の語を含む語がなかった。"); return
    print(f"- 買う場所で最も多く探されているのは「{rows[0][0]}」（月{f(rows[0][1])}回、{rows[0][1]/tot*100:.0f}％）。")
    if len(rows)>1: print(f"- 次いで「{rows[1][0]}」（{f(rows[1][1])}回）" + (f"、「{rows[2][0]}」（{f(rows[2][1])}回）。" if len(rows)>2 else "。"))
    print(f"- 買う場所を含む検索は合計で月{f(tot)}回。\n")
    print("| 買う場所 | 月の回数 | 主な語 |\n|---|---:|---|")
    for k,n,L in rows: print(f"| {k} | {f(n)} | {' ／ '.join(f'{w}（{f(c)}）' for w,c in L[:3])} |")
    foot("intent_finder（カテゴリの関連語）から買う場所の語を含む語を選び → keyword_info。1語は表の上の項目から順に1つだけに数える。")
FEAT={"AIの回答（AI Overview）":["f_ai_overview"],"動画":["f_video_carousels","f_video_results","f_organic_results_video","f_featured_snippet_video_exist"],"SNS":["f_sns","f_twitter"],"画像":["f_images"],"ショッピング・商品比較":["f_product_comparison"],"広告":["f_ads_top","f_ad_top","f_ads_bottom","f_ad_bottom"],"よくある質問":["f_people_also_ask_for"],"強調スニペット":["f_featured_snippet","f_featured_snippet_ordered_list","f_featured_snippet_unordered_list","f_featured_snippet_table"],"口コミ評価つきの結果":["f_organic_results_rating"],"ナレッジパネル":["f_knowledge_panel"],"地図・店舗":["f_local_results"],"ニュース":["f_articles"]}
def _all(pk,n=30):
    rs=[x for x in load(pk) if x.get('features') is not None or x.get('demography') is not None]
    ex=DICT['exclude'] if DICT else []
    rs=[x for x in rs if not any(e in x['keyword'].lower() for e in ex)]
    rs.sort(key=lambda x:-(x.get('ads_metrics',{}).get('volume_avg') or 0)); return rs[:int(n)]
def q8(pk,n=30):
    rs=_all(pk,n); W=sum(x['ads_metrics']['volume_avg'] for x in rs) or 1
    rows=[]
    for k,fs in FEAT.items():
        hit=[x for x in rs if any((x.get('features') or {}).get(c) for c in fs)]
        rows.append((k,sum(x['ads_metrics']['volume_avg'] for x in hit)/W*100,len(hit),[x['keyword'] for x in hit][:3]))
    rows=[r for r in rows if r[2]]; rows.sort(key=lambda r:-r[1])
    head("どんな情報源を見ているか（検索結果に出るもの）")
    print(f"- 検索数の多い{len(rs)}語の検索結果で最も多く出るのは「{rows[0][0]}」（検索数の{rows[0][1]:.0f}％の語で表示）。")
    print(f"- 次いで「{rows[1][0]}」（{rows[1][1]:.0f}％）、「{rows[2][0]}」（{rows[2][1]:.0f}％）。")
    v=[r for r in rows if r[0] in ('動画','SNS')]
    print(f"- 動画は検索数の{next((r[1] for r in rows if r[0]=='動画'),0):.0f}％、SNSは{next((r[1] for r in rows if r[0]=='SNS'),0):.0f}％の語で出る。\n")
    print("| 検索結果に出るもの | 検索数に占める割合 | 語の数 | 例 |\n|---|---:|---:|---|")
    for k,p,c,ex in rows: print(f"| {k} | {p:.0f}％ | {c} | {' ／ '.join(ex)} |")
    foot("keyword_info（data_type: all）の検索結果の種類。割合は、その種類が出る語の検索数の合計÷全体の検索数。検索結果は取得時点のもの。")
def q9(pk,n=30):
    rs=[x for x in _all(pk,n) if x.get('demography')]
    if not rs:
        head("どんな人が探しているか（性別・年代）")
        print("- この国の検索データには性別・年代の情報が含まれていないため、答えられない（日本では取得できなかった）。")
        print("- 性別・年代は、アンケートやパネル調査（Knownsなど）で補う。")
        print("- 検索語に含まれる属性（「50代」「メンズ」など）の検索数は、Q2・Q4の語から確認できる。")
        foot("keyword_info（data_type: all）の demography が全語で空だった。"); return
    W=sum(x['ads_metrics']['volume_avg'] for x in rs) or 1
    g=lambda key:sum((x['demography'].get(key) or 0)*x['ads_metrics']['volume_avg'] for x in rs)/W
    fem,mal=g('f_gender_ratio'),g('m_gender_ratio')
    ages=[("12歳以下","a0_ratio"),("13〜19歳","a13_ratio"),("20〜24歳","a20_ratio"),("25〜29歳","a25_ratio"),("30代","a30_ratio"),("40代","a40_ratio"),("50歳以上","a50_ratio")]
    av=[(l,g(k)) for l,k in ages]; s=sum(v for _,v in av) or 1; av=[(l,v/s*100) for l,v in av]; top=sorted(av,key=lambda t:-t[1])
    sk=fem+mal or 1
    fw=[x['keyword'] for x in rs if x['demography'].get('f_gender')][:3]; mw=[x['keyword'] for x in rs if x['demography'].get('m_gender')][:3]
    head("どんな人が探しているか（性別・年代）")
    print(f"- 検索数で重みづけした性別の割合は、女性{fem/sk*100:.0f}％、男性{mal/sk*100:.0f}％。")
    print(f"- 年代で最も多いのは{top[0][0]}（{top[0][1]:.0f}％）、次いで{top[1][0]}（{top[1][1]:.0f}％）、{top[2][0]}（{top[2][1]:.0f}％）。")
    print(f"- 女性に偏る語の例：{'、'.join(fw) or 'なし'}。男性に偏る語の例：{'、'.join(mw) or 'なし'}。\n")
    print("| 年代 | 割合 |\n|---|---:|")
    for l,v in av: print(f"| {l} | {v:.0f}％ |")
    foot(f"keyword_info（data_type: all）の性別・年代の推定値。検索数の多い{len(rs)}語を検索数で重みづけ。Googleの推定で、目安として扱う。")
DOMTYPE={"医療機関・薬局":["clinic","iin.","-iin","hospital","byouin","naika","-ph.","pharmacy","yakkyoku","kusuri"],"EC・通販":["amazon.","rakuten.","matsukiyo","cocokara","welcia","sundrug","shopping.yahoo","lohaco","qoo10","yodobashi","zozo"],"比較・ランキング":["my-best","mybest","kakaku","ldk","the360","hikaku","ranking","osusume"],"口コミサイト":["cosme.net","lipscosme","minhyo"],"動画":["youtube.","tiktok."],"SNS":["instagram.","x.com","twitter.","threads."],"Q&A・掲示板":["chiebukuro","oshiete","komachi","detail.chiebukuro","5ch","2ch"],"公的機関":[".go.jp",".lg.jp","mhlw","nta.go","meti.go"],"百科・辞書":["wikipedia"]}
def q10(p):
    items=load(p); cnt=collections.Counter(); per=collections.defaultdict(collections.Counter)
    brands=DICT['brands'] if DICT else {}
    for it in items:
        d=it.get('data') or {}; blocks=d if isinstance(d,list) else [d]
        for blk in blocks:
            if not isinstance(blk,dict): continue
            for r in blk.get('references',[]):
                u=(r.get('url') or '').lower(); m=re.match(r'https?://([^/]+)',u)
                if not m or 'google.' in m.group(1): continue
                host=m.group(1).replace('www.','')
                t=next((k for k,v in brands.items() if v.get('url') and v['url'].lower() in u),None)
                typ='自社の公式サイト' if t and brands[t].get('own') else ('ブランドの公式サイト' if t else next((k for k,ts in DOMTYPE.items() if any(s in u for s in ts)),None))
                mk=[m.lower() for m in (DICT.get('maker_domains',[]) if DICT else [])]
                if typ is None and any(x in host for x in ['shiseido','kao','kose','chifure','muji','orbis','rohto','dhc','eole','lepeel']+mk): typ='ブランドの公式サイト'
                if typ is None and DICT and any(x in host for x in DICT.get('rival_domains',[])): typ='競合の会社サイト（候補）'
                if typ is None and DICT and any(x in host for x in DICT.get('compare_domains',[])): typ='比較・ランキング'
                typ=typ or 'その他（メディア・個人・企業サイト）'
                cnt[typ]+=1; per[typ][host]+=1
    tot=sum(cnt.values()) or 1; rows=cnt.most_common()
    head("AIは何を根拠に答えているか（引用元の種類）")
    print(f"- AIの回答{len(items)}語の引用元{tot}件のうち、最も多いのは「{rows[0][0]}」（{rows[0][1]/tot*100:.0f}％）。")
    if len(rows)>1: print(f"- 次いで「{rows[1][0]}」（{rows[1][1]/tot*100:.0f}％）、「{rows[2][0]}」（{rows[2][1]/tot*100:.0f}％）。" if len(rows)>2 else f"- 次いで「{rows[1][0]}」（{rows[1][1]/tot*100:.0f}％）。")
    print(f"- 自社の公式サイトは{cnt.get('自社の公式サイト',0)}件（{cnt.get('自社の公式サイト',0)/tot*100:.0f}％）。\n")
    print("| 引用元の種類 | 件数 | 割合 | 主なサイト |\n|---|---:|---:|---|")
    for k,c in rows: print(f"| {k} | {c} | {c/tot*100:.0f}％ | {'、'.join(h for h,_ in per[k].most_common(3))} |")
    foot("ai_overview の引用元カード（references）のURLを種類に分けて数えた。Googleの内部リンクは除く。ブランドの公式サイトはURLとドメイン名からの推定。")


# ---- 追加5問（Q11〜Q15） ----
def _recs(*ps):
    out={}
    for p in ps:
        for x in load(p): out.setdefault(x['keyword'],x)
    return list(out.values())
def _avg12(x):
    mv=x.get('monthly_volume') or []
    return sum(m['total'] for m in mv[-12:])/12 if mv else (x.get('ads_metrics',{}).get('volume_avg') or 0)
def _dedupe(rs):
    seen=set(); out=[]
    pref=set(w for b in (DICT['brands'].values() if DICT else []) for w in b['words'])
    for x in sorted(rs,key=lambda x:(-_avg12(x), x['keyword'] not in pref)):
        mv=x.get('monthly_volume'); key=tuple(m['total'] for m in mv[-24:]) if mv else (x['ads_metrics'].get('volume_avg'),x['ads_metrics'].get('volume_total'),x['ads_metrics'].get('cpc'))
        if key in seen: continue
        seen.add(key); out.append(x)
    return out
def q11(pk,pi=None):
    ex=DICT['exclude'] if DICT else []
    rs=_dedupe([x for x in _recs(pk) if not any(e in x['keyword'].lower() for e in ex)])
    tot=sum(_avg12(x) for x in rs); n_all=len([w for w in load(pi) if not any(e in w.lower() for e in ex)]) if pi else None
    seeds=[x for x in rs if DICT and x['keyword'] in DICT['seeds']]
    top=rs[:5]
    head("この市場にどれくらい関心があるか")
    print(f"- 検索数の多い{len(rs)}語（言い換えは1つに）の合計で、月におよそ{f(tot)}回探されている。")
    print(f"- 最も多い語は「{top[0]['keyword']}」（月{f(_avg12(top[0]))}回、{_avg12(top[0])/tot*100:.0f}％）。上位5語で{sum(_avg12(x) for x in top)/tot*100:.0f}％を占める。")
    print(f"- 関連語は月10回以上のものが{n_all}語ある（別ジャンルの語を除く）。表の合計はこのうち検索数の多い語だけなので、実際の関心の量はこれより大きい。\n" if n_all else "- 表の合計は検索数の多い語だけなので、実際の関心の量はこれより大きい。\n")
    print("| 語 | 月平均（直近12ヶ月） | 割合 |\n|---|---:|---:|")
    for x in rs[:10]: print(f"| {x['keyword']} | {f(_avg12(x))} | {_avg12(x)/tot*100:.0f}％ |")
    foot("keyword_info（直近12ヶ月の月平均）。金額の市場規模ではなく、検索で見た関心の量。")
def q12(pk):
    own=[(k,b) for k,b in DICT['brands'].items() if b.get('own')][0]; name,b=own
    exc=DICT['own_products']['exclude']
    rs=_dedupe([x for x in load(pk) if any(n in x['keyword'] for n in b['names'])])
    prod=[x for x in rs if not any(e in x['keyword'] for e in exc)]; other=[x for x in rs if x not in prod]
    tp=sum(_avg12(x) for x in prod); to=sum(_avg12(x) for x in other)
    groups={}
    for x in prod:
        w=x['keyword']; k='購入後の手続き（ログイン・解約など）' if any(t in w for t in DICT.get('after',[])) and not any(t in w for t in ['解約できない','解約 できない']) else next((g for g,ts in DICT['anxiety'].items() if any(t.replace(' ','') in w.replace(' ','') for t in ts)),None)
        if k is None:
            rest=w
            for p in sorted(DICT.get('product_names',[]),key=len,reverse=True): rest=rest.replace(p,' ')
            k='ブランド名・商品名だけ' if rest.strip()=='' else 'その他'
        groups.setdefault(k,[]).append(x)
    rows=sorted([(k,sum(_avg12(x) for x in L),L) for k,L in groups.items()],key=lambda r:-r[1])
    main=[x for x in prod if x['keyword'] in b['words']]; yo=yoy(main[0]['monthly_volume']) if main and main[0].get('monthly_volume') else (None,None,None)
    head("自社ブランドはどれくらい、何と一緒に探されているか")
    print(f"- 「{name}」の商品に関する検索は、直近12ヶ月の月平均でおよそ{f(tp)}回（{len(prod)}語）。" + (f"主な語「{main[0]['keyword']}」は前年比{pct(yo[1])}。" if yo[1] is not None else ""))
    print(f"- 一緒に探される内容で多いのは「{rows[0][0]}」（{f(rows[0][1])}回）、次いで「{rows[1][0]}」（{f(rows[1][1])}回）。" if len(rows)>1 else "")
    print(f"- 辞書に保存した語の範囲で集計した（別商品・会社情報の語は除く）。\n")
    print("| 一緒に探される内容 | 月の回数 | 主な語 |\n|---|---:|---|")
    for k,n,L in rows: print(f"| {k} | {f(n)} | {' ／ '.join(f'{x["keyword"]}（{f(_avg12(x))}）' for x in L[:3])} |")
    foot("辞書に保存した自社ブランドの語。回数は直近12ヶ月の月平均（Q4は直近3ヶ月の平均なので数字が異なる）。分類は辞書の不安の分け方を使う。")
def q13(p,maxlen=70):
    items=load(p); names={k:v['names'] for k,v in DICT['brands'].items()}
    out={k:[] for k in names}; kwc={k:set() for k in names}
    for it in items:
        d=it.get('data') or {}
        def walk(o):
            if isinstance(o,dict):
                for kk,vv in o.items():
                    if kk=='snippet' and isinstance(vv,str): yield vv
                    else: yield from walk(vv)
            elif isinstance(o,list):
                for vv in o: yield from walk(vv)
        for sn in walk(d.get('text_blocks',[])):
            for k,ns in names.items():
                if any(n in sn for n in ns):
                    kwc[k].add(it['keyword'])
                    t=re.sub(r'この商品をプロダクト ?ビューアで確認します。?','',sn.strip().replace('\n',' '))
                    t=re.sub(r'[^\s。、）)]{1,20}\+\d+$','',t).strip()   # 末尾の引用元表示（例：無印良品ネットストア+2）を除く
                    if len(t)>maxlen: t=t[:maxlen]+'…'
                    if t not in out[k]: out[k].append(t)
    rows=sorted(names,key=lambda k:-len(kwc[k])); own=[k for k,v in DICT['brands'].items() if v.get('own')][0]
    head("AIは自社と競合をどう紹介しているか")
    print(f"- AIの回答{len(items)}語のうち、最も多くの語で紹介されているのは{rows[0]}（{len(kwc[rows[0]])}語）。")
    print(f"- 自社（{own}）が紹介されたのは{len(kwc[own])}語。")
    shown=[k for k in rows if kwc[k]][:6]
    print(f"- 下の表は、AIの回答の中でそのブランドに触れた文の書き出し（各ブランド最大2つ）。\n")
    print("| ブランド | 紹介された語の数 | AIの回答での書かれ方（抜粋） |\n|---|---:|---|")
    for k in shown: print(f"| {'**'+k+'**' if k==own else k} | {len(kwc[k])} | {' ／ '.join(out[k][:2])} |")
    if not kwc[own]: print(f"| **{own}** | 0 | （紹介なし） |")
    foot("ai_overview の回答本文（第三者が書いた内容をAIが要約したもの）。抜粋は書き出しのみ。取得日は語ごとに異なる。")
def q14(*ps):
    ex=DICT['exclude'] if DICT else []; bn=[n.lower().replace(' ','') for b in (DICT['brands'].values() if DICT else []) for n in b['names']]+[m.lower() for m in (DICT.get('makers',[]) if DICT else [])]+[t.lower() for ts in (DICT.get('segments',{}).values() if DICT else []) for t in ts if t not in ('メンズ','男性')]
    seedtok=['オールインワン','オール インワン']+[t for s in (DICT['seeds'] if DICT else []) for t in s.split()]
    stop=set(['の','と','は','に','を','で','とは','イン','オール','ジェル','ゲル','クリーム','化粧品','スキンケア','インゲル'])
    bn0=[n for b in (DICT['brands'].values() if DICT else []) for n in b['names']]+(list(DICT['brands']) if DICT else [])+(DICT.get('makers',[]) if DICT else [])
    allb=[n.lower().replace(' ','') for n in bn0]
    rs=_dedupe([x for x in _recs(*ps) if not any(e in x['keyword'].lower() for e in ex) and not any(n and n in x['keyword'].lower().replace(' ','') for n in allb)])   # カテゴリと一緒に使われる言葉を見るので、ブランド名を含む語は除く
    c=collections.Counter(); exs=collections.defaultdict(list)
    for x in rs:
        t=x['keyword']
        keep=DICT.get('keep_terms',[]) if DICT else []
        for i,kt in enumerate(keep): t=re.sub(' ?'.join(map(re.escape,kt.replace(' ',''))),f' @{i}@ ',t)   # 意味のある複合語（例：ヘム鉄、経営力向上計画）は、空白が入った表記も含めて先に守る
        cat=DICT.get('category_terms',[]) if DICT else []
        for nm in sorted(set(bn0+seedtok+cat),key=len,reverse=True):   # ブランド名・カテゴリ語は、間に空白が入った表記も含めて先に取り除く
            nm=nm.replace(' ','')
            if nm: t=re.sub(' ?'.join(map(re.escape,nm)),' ',t,flags=re.I)
        for i,kt in enumerate(keep): t=t.replace(f'@{i}@',kt)
        for tok in t.split():
            tok=re.sub(r'^の(?=..)','',tok)   # 「鉄分 の食べ物」の「の」など、語頭の助詞は外す
            tl=tok.lower()
            if tl in stop or any(b in tl or tl in b for b in bn) or len(tok)<2: continue   # ブランド名・メーカー名とその一部は除く
            c[tok]+=_avg12(x); exs[tok].append(x['keyword'])
    top=c.most_common(15); tot=sum(_avg12(x) for x in rs) or 1
    head("どんな言葉で伝えるべきか（実際に検索される言葉）")
    if not top: print("- ブランド名を含まないカテゴリの語が辞書にない。カテゴリの関連語（Q2の keyword_info など）のファイルも渡す。"); return
    print(f"- カテゴリ語と一緒に検索される言葉で最も多いのは「{top[0][0]}」（月{f(top[0][1])}回分の語に含まれる）。")
    if len(top)>1: print(f"- 次いで{''.join('「'+w+'」' for w,_ in top[1:5])}。")
    print("- ブランド名は除いている。見出しや広告文には、上位の言葉をそのまま使うと検索の言葉と一致する。\n")
    print("| 言葉 | その言葉を含む語の検索数（月） | 例 |\n|---|---:|---|")
    for w,n in top: print(f"| {w} | {f(n)} | {' ／ '.join(exs[w][:2])} |")
    foot(f"keyword_info の語{len(rs)}語（言い換えは1つに）を、カテゴリ語・ブランド名を除いた言葉に分け、その言葉を含む語の検索数を足した。")
def q15(pk):
    own=[b for b in DICT['brands'].values() if b.get('own')][0]; exc=DICT['own_products']['exclude']
    keep=DICT.get('retention',{"続けるための確認（詰め替え・使い方・買える場所）":["詰め替え","使い方","順番","どこで","ドラッグストア","最安","定期","まとめ買い"],"離れる兆し（販売終了・効果なし・合わない・解約）":["販売終了","終売","廃盤","効果なし","効果 なし","効かない","合わない","肌荒れ","解約","やめ","乗り換え","代わり","後継"]})
    rs=_dedupe([x for x in load(pk) if any(n in x['keyword'] for n in own['names']) and not any(e in x['keyword'] for e in exc)])
    rows=[]
    for k,ts in keep.items():
        L=[x for x in rs if any(t.replace(' ','') in x['keyword'].replace(' ','') for t in ts)]
        rows.append((k,sum(_avg12(x) for x in L),sorted(L,key=lambda x:-_avg12(x))))
    head("続ける理由・離れる兆しは何か（購入後の検索）")
    for k,n,L in rows: print(f"- 「{k}」の検索は直近12ヶ月の月平均で{f(n)}回（{len(L)}語）。")
    big=max(rows,key=lambda r:r[1]); print(f"- 多いのは「{big[0]}」。最も多い語は「{big[2][0]['keyword']}」（{f(_avg12(big[2][0]))}回）。\n" if big[2] else "")
    print("| 購入後の検索 | 月の回数 | 主な語 |\n|---|---:|---|")
    for k,n,L in rows: print(f"| {k} | {f(n)} | {' ／ '.join(f'{x["keyword"]}（{f(_avg12(x))}）' for x in L[:3]) or '―'} |")
    foot("辞書に保存した自社ブランドの語のうち、購入後の行動を表す語。分け方は辞書の retention（なければ既定の語）。")

def cache_words(intent_file=None):
    """月1回の更新で取り直す語：自社ブランドの関連語（自社商品に絞る）＋ブランド×不安の組み合わせ＋各ブランドの語＋起点語"""
    own=[b for b in DICT['brands'].values() if b.get('own')][0]
    inc=DICT['own_products']['include']; exc=DICT['own_products']['exclude']
    ws=[]
    if intent_file:
        ws+=[w for w in load(intent_file) if any(n in w for n in own['names']) and any(i in w for i in inc) and not any(e in w for e in exc)]
    import io,contextlib
    buf=io.StringIO()
    with contextlib.redirect_stdout(buf): combos()
    ws+=json.loads(buf.getvalue())
    for b in DICT['brands'].values(): ws+=b['words']
    ws+=DICT['seeds']
    print(json.dumps(list(dict.fromkeys(ws))[:1000],ensure_ascii=False))
def build_cache(dict_path,*files):
    recs={}
    for fn in files:
        x=json.load(open(fn)); x=x['data'] if isinstance(x,dict) else x
        for r in x: recs[r['keyword']]=r
    d=json.load(open(dict_path))
    import datetime
    d['cache']={'fetched':datetime.date.today().isoformat(),'note':'月1回、cache-words の語で keyword_info（ads_info）を1回取り直して上書きする','records':list(recs.values())}
    json.dump(d,open(dict_path,'w'),ensure_ascii=False,indent=1)
    print(f"保存した語 {len(recs)}語 / 取得日 {d['cache']['fetched']}")
def filt(pi,n=50):
    ws=load(pi); ex=DICT['exclude'] if DICT else []
    print(json.dumps([w for w in ws if not any(e in w.lower() for e in ex)][:int(n)],ensure_ascii=False))
def combos():
    own=[b for b in DICT['brands'].values() if b.get('own')][0]
    bases=own['words']+[own['names'][0]+' '+p for p in DICT['own_products'].get('names_for_combo',[])]
    terms=DICT.get('combo_terms') or ['危険','副作用','安全','怪しい','詐欺','口コミ','評判','効果','効果 なし','効果 いつから','解約できない','定期','値段','高い','最安','クーポン','飲み方','何歳から','子供','下痢','便秘']
    print(json.dumps(list(dict.fromkeys([b+' '+t for b in bases for t in terms]))[:100],ensure_ascii=False))
def spec():
    print(';'.join(f"{k}={'|'.join(v['words'])}" for k,v in DICT['brands'].items() if v.get('words')))   # 数える語のないブランド（名前だけ登録）は比べない
def rivals():
    print(';'.join('|'.join([k]+v['names']) for k,v in DICT['brands'].items() if not v.get('own')))

def _brand_of(w):
    """語に含まれるブランド（辞書の名前。長い名前から照合。2文字の名前も照合する）"""
    nw=re.sub(r'\s','',w).lower(); out=[]
    for k,b in DICT['brands'].items():
        ns=sorted({k}|set(b.get('names',[])),key=len,reverse=True)
        if b.get('own'): ns+=DICT.get('own_products',{}).get('include',[])
        if any(len(re.sub(r'\s','',x))>=2 and re.sub(r'\s','',x).lower() in nw for x in ns): out.append(k)
    return out
def _brand_themes():
    th=DICT.get('brand_themes')
    if th: return list(th.items())
    return [('加入後の手続き',DICT.get('after',[]))]+list(DICT['anxiety'].items())
def q17(pk,minv=1000):
    """自社と競合は、それぞれどんなことと一緒に関心を持たれているか（会社名だけの検索を除いた中の割合）"""
    TH=_brand_themes(); ex=DICT.get('brand_themes_exclude',[])
    rs=_dedupe([x for x in load(pk) if not any(e in x['keyword'] for e in ex)])
    M=collections.defaultdict(collections.Counter); ex_=collections.defaultdict(list); name_only=collections.Counter()
    for x in rs:
        w=x['keyword']; b=_brand_of(w)
        if not b: continue
        b=b[0]; v=_avg12(x)
        t=next((k for k,ts in TH if any(y in w.lower() for y in ts)),None)
        if t is None: name_only[b]+=v; continue
        M[b][t]+=v; ex_[(b,t)].append((v,w))
    own=[k for k,b in DICT['brands'].items() if b.get('own')][0]
    tot={b:sum(c.values()) for b,c in M.items()}
    bs=[b for b in sorted(tot,key=lambda b:-tot[b]) if tot[b]>=float(minv) or b==own]
    themes=[k for k,_ in TH]
    head("自社と競合は、それぞれどんなことと一緒に関心を持たれているか")
    def top(b,n=2): return [(t,M[b][t]/tot[b]*100) for t,_ in M[b].most_common(n)]
    lead=[b for b in bs if b!=own][:3]
    print(f"- 比べた{len(bs)}社のうち、"+"、".join(f"{b}は「{top(b,1)[0][0]}」（{top(b,1)[0][1]:.0f}％）" for b in lead)+"が最も大きい。")
    if own in bs: print(f"- 自社（{own}）は「{top(own,1)[0][0]}」が{top(own,1)[0][1]:.0f}％で最も大きく、次いで「{top(own,2)[1][0]}」（{top(own,2)[1][1]:.0f}％）。" if len(M[own])>1 else f"- 自社（{own}）は「{top(own,1)[0][0]}」が最も大きい。")
    print(f"- 割合は、会社名だけの検索を除き、会社名と一緒に使われた言葉の中で比べた。\n")
    print("| ブランド | 目立つ関心 | 一緒の関心（月の回数） | "+" | ".join(themes)+" | 会社名だけ（月の回数） |\n|---|---|---:|"+"---:|"*len(themes)+"---:|")
    for b in bs:
        nm=f"**{b}**" if b==own else b
        tops='、'.join(t for t,v in top(b))
        print(f"| {nm} | {tops} | {f(tot[b])} | "+" | ".join(f"{M[b][t]/tot[b]*100:.0f}％" if M[b][t] else '―' for t in themes)+f" | {f(name_only[b])} |")
    print("\n| ブランド | 関心 | 主な語 |\n|---|---|---|")
    for b in bs:
        for t,_ in M[b].most_common(2):
            print(f"| {'**'+b+'**' if b==own else b} | {t} | {' ／ '.join(f'{w}（{f(v)}）' for v,w in sorted(ex_[(b,t)],reverse=True)[:3])} |")
    small=[b for b in tot if b not in bs]
    if small: print(f"\n関心の語が少ない（月{f(float(minv))}回未満）ため比べなかった会社：{'、'.join(small)}")
    foot("intent_finder（各社の名前）→ keyword_info（ads_info）。回数は直近12ヶ月の月平均。内容の分け方は辞書の brand_themes（なければ不安の分け方と加入後の語）。1語は表の左の内容から順に1つだけに数える。")
def q18(pp):
    """ネットで自社と比べられている競合はどこか（自社の名前を通る検索の流れの前後に出る競合）"""
    P=load(pp); own=[k for k,b in DICT['brands'].items() if b.get('own')][0]
    bef=collections.Counter(); aft=collections.Counter(); ex_=collections.defaultdict(collections.Counter); n=0
    for p in P:
        idx=[i for i,x in enumerate(p) if own in _brand_of(x)]
        if not idx: continue
        n+=1
        for x in set(p[:idx[0]]):
            for b in _brand_of(x):
                if b!=own: bef[b]+=1; ex_[b][x]+=1
        for x in set(p[idx[-1]+1:]):
            for b in _brand_of(x):
                if b!=own: aft[b]+=1; ex_[b][x]+=1
    allb=collections.Counter(); allb.update(bef); allb.update(aft)
    rows=allb.most_common()
    head("ネットで自社と比べられている競合はどこか")
    if not rows:
        print("- 自社の名前を通る検索の流れに、競合の名前は出てこなかった。"); foot("path_finder（自社の名前）。"); return
    print(f"- 自社（{own}）の名前を通る検索の流れ{f(n)}本のうち、最も多く一緒に出る競合は「{rows[0][0]}」（{f(rows[0][1])}本）。")
    if len(rows)>1: print(f"- 次いで「{rows[1][0]}」（{f(rows[1][1])}本）" + (f"、「{rows[2][0]}」（{f(rows[2][1])}本）。" if len(rows)>2 else "。"))
    print(f"- 自社より前に出る流れは{f(sum(bef.values()))}本、後に出る流れは{f(sum(aft.values()))}本。\n")
    print("| 競合 | 一緒に出た流れ（本） | 自社より前 | 自社より後 | 主な語 |\n|---|---:|---:|---:|---|")
    for b,c in rows: print(f"| {b} | {f(c)} | {f(bef[b])} | {f(aft[b])} | {' ／ '.join(f'{w}（{k}）' for w,k in ex_[b].most_common(3))} |")
    foot(f"path_finder（自社の名前「{'」「'.join(DICT['brands'][own].get('words',[])[:1])}」、検索の流れ最大1,000本）。1本の流れに同じ競合が何度出ても1本と数える。数えているのは流れの本数で、検索の回数ではない。")

def q19(pp,minn=3):
    """何がきっかけで、このカテゴリを探し始めるか（カテゴリ語の検索の流れで、カテゴリ語より前に外から入ってきた語を、辞書のきっかけの型に当てる）"""
    P=load(pp); seeds=[re.sub(r'\s','',w).lower() for w in DICT['seeds'][:1]]
    cat_rx=DICT.get('cep_category_rx','保険')
    TY=list(DICT.get('cep_types',{}).items())
    def tys(w):   # 1語が複数の型に当たってよい（例：「猫 聴力 検査 費用」は症状と治療費の両方）
        w2=re.sub(r'\s','',w).lower(); return [k for k,ts in TY if any(re.sub(r'\s','',t).lower() in w2 for t in ts)]
    cnt=collections.Counter(); ex_=collections.defaultdict(collections.Counter); n_ext=0; unk=collections.Counter()
    for p in P:
        i=next((j for j,x in enumerate(p) if re.sub(r'\s','',x).lower() in seeds),None)
        if not i: continue
        ws=[x for x in p[:i] if not _brand_of(x) and not re.search(cat_rx,x)]
        if not ws: continue
        n_ext+=1
        for k in {k for x in ws for k in tys(x)}: cnt[k]+=1
        for x in set(ws):
            ks=tys(x)
            for k in ks: ex_[k][x]+=1
            if not ks: unk[x]+=1
    rows=[(k,c) for k,c in cnt.most_common() if c>=int(minn)]; small=[k for k,c in cnt.most_common() if c<int(minn)]
    head("何がきっかけで、このカテゴリを探し始めるか")
    if not rows:
        print(f"- 外から入ってきた検索の流れが{n_ext}本しかなく、きっかけを言えるだけの材料がない。"); foot("path_finder（カテゴリ語）。"); return
    print(f"- 「{DICT['seeds'][0]}」の前に、外から入ってきた検索の流れは{f(n_ext)}本。最も多いきっかけは「{rows[0][0]}」（{f(rows[0][1])}本）。")
    if len(rows)>1: print(f"- 次いで「{rows[1][0]}」（{f(rows[1][1])}本）" + (f"、「{rows[2][0]}」（{f(rows[2][1])}本）。" if len(rows)>2 else "。"))
    print(f"- どの型にも当てはまらない語を含む流れもある（主な語：{'、'.join(w for w,_ in unk.most_common(3))}）。\n" if unk else "\n")
    print("| きっかけ | 流れ（本） | 主な語 |\n|---|---:|---|")
    for k,c in rows: print(f"| {k} | {f(c)} | {' ／ '.join(f'{w}（{v}）' for w,v in ex_[k].most_common(3))} |")
    if small: print(f"\n流れが{minn}本未満のため載せなかったきっかけ：{'、'.join(small)}")
    foot(f"path_finder（カテゴリ語「{DICT['seeds'][0]}」、検索の流れ最大1,000本、1回）。カテゴリ語より前にある語のうち、会社名と「{cat_rx}」を含む語を除いたものを外から入ってきた語とし、辞書の cep_types に当てた。1本の流れで同じきっかけは1本と数え、1語が2つの型に当たるときは両方に数える。数えているのは流れの本数で、検索の回数ではない。")

def q20(plist,pkis,minw=10,minv=1000):
    """どんな目的の人が探しているか（ジョブ別のペルソナ）。共起語を辞書の job_personas の言葉で分け、根拠の語と検索数が足りるものだけ出す"""
    kw=load(plist); recs=[]
    for p in pkis.split('|'): recs+=load(p)
    V={x['keyword']:x for x in recs if x.get('monthly_volume')}
    def prev12(x):
        mv=x.get('monthly_volume') or []; return sum(m.get('total',0) for m in mv[-24:-12])/12 if len(mv)>=24 else 0
    rows=[]; small=[]
    for P in DICT.get('job_personas',[]):
        ts=[re.sub(r'\s','',t).lower() for t in P['terms']]
        ws=[w for w in kw if not _brand_of(w) and any(t in re.sub(r'\s','',w).lower() for t in ts)]
        seen=set(); a=b=0; got=[]
        for w in ws:
            if w not in V: continue
            x=V[w]; key=(round(_avg12(x)),round(prev12(x)))
            if key in seen: continue
            seen.add(key); a+=_avg12(x); b+=prev12(x); got.append((_avg12(x),w))
        got.sort(reverse=True)
        if len(got)>=int(minw) and a>=float(minv): rows.append((P,a,(a/b-1)*100 if b else None,len(got),got))
        else: small.append(P['name'])
    rows.sort(key=lambda r:-r[1])
    head("どんな目的の人が探しているか（ジョブ別のペルソナ）")
    if not rows:
        print("- 目的ごとに分けられるだけの言葉がなかった。"); foot("intent_finder（カテゴリ語）＋keyword_info。"); return
    print(f"- 根拠の言葉が足りる目的は{len(rows)}つ。最も大きいのは「{rows[0][0]['name']}」（月{f(rows[0][1])}回）。")
    if len(rows)>1: print("- 次いで"+"、".join(f"「{r[0]['name']}」（{f(r[1])}回）" for r in rows[1:3])+"。")
    print(f"- 1つの言葉が2つの目的に入ることがある。回数は検索の回数で、人数ではない。\n")
    print("| ペルソナ | 関心の大きさ（月の回数） | 前年比 | 根拠の言葉（語） | ジョブ | 主な語 |\n|---|---:|---:|---:|---|---|")
    for P,a,y,n_,got in rows: print(f"| {P['name']} | {f(a)} | {pct(y)} | {n_} | {P['job']} | {' ／ '.join(f'{w}（{f(v)}）' for v,w in got[:3])} |")
    if small: print(f"\n根拠の言葉が{minw}語未満か、月{f(float(minv))}回未満のため載せなかった目的：{'、'.join(small)}")
    foot("intent_finder（カテゴリ語の関連語）を辞書の job_personas の言葉で分け → keyword_info（検索数が分かる語だけ数える）。回数は直近12ヶ月の月平均で、同じ検索数の言い換えは1つにまとめた。年齢・性別などの属性は検索データからはわからないため書かない。")

def q21(plist,pkis):
    """〇〇に関する悩みや不安は何か（会社名・申し込む場所を除いた関連語を、辞書の不安の分け方に当てる）"""
    kw=load(plist); recs=[]
    for p in pkis.split('|'): recs+=load(p)
    V={x['keyword']:x for x in recs if x.get('monthly_volume')}
    st=[t for ts in (DICT.get('stores') or {}).values() for t in ts]
    exr=DICT.get('anxiety_exclude_rx')
    def prev12(x):
        mv=x.get('monthly_volume') or []; return sum(m.get('total',0) for m in mv[-24:-12])/12 if len(mv)>=24 else 0
    M=collections.Counter(); Pv=collections.Counter(); nw=collections.Counter(); ex_=collections.defaultdict(list); seen=collections.defaultdict(set)
    for w in kw:
        if _brand_of(w) or any(t in w.lower() for t in st) or (exr and re.search(exr,w)) or w not in V: continue
        w2=re.sub(r'\s','',w).lower(); x=V[w]; key=(round(_avg12(x)),round(prev12(x)))
        for k,ts in DICT['anxiety'].items():
            if any(re.sub(r'\s','',t).lower() in w2 for t in ts) and key not in seen[k]:
                seen[k].add(key); M[k]+=_avg12(x); Pv[k]+=prev12(x); nw[k]+=1; ex_[k].append((_avg12(x),w))
    rows=M.most_common()
    cat=DICT['seeds'][0]
    head(f"{cat}に関する悩みや不安は何か")
    print(f"- 最も大きいのは「{rows[0][0]}」（月{f(rows[0][1])}回）、次いで「{rows[1][0]}」（{f(rows[1][1])}回）。")
    up=[k for k,v in rows if Pv[k] and v/Pv[k]>1.05]; dn=[k for k,v in rows if Pv[k] and v/Pv[k]<0.95]
    print(f"- 前の年より大きくなっているのは"+("、".join(f"「{k}」" for k in up) if up else "なし")+"。小さくなっているのは"+("、".join(f"「{k}」" for k in dn) if dn else "なし")+"。")
    print("- 会社名や申し込む場所の言葉は除いた。1つの言葉が2つの不安に入ることがある。\n")
    print("| 悩み・不安 | 関心の大きさ（月の回数） | 前年比 | 根拠の言葉（語） | 主な語 |\n|---|---:|---:|---:|---|")
    for k,v in rows: print(f"| {k} | {f(v)} | {pct((v/Pv[k]-1)*100 if Pv[k] else None)} | {nw[k]} | {' ／ '.join(f'{w}（{f(a)}）' for a,w in sorted(ex_[k],reverse=True)[:3])} |")
    foot("intent_finder（カテゴリ語の関連語）から会社名・申し込む場所の語を除き、辞書の不安の分け方に当てた → keyword_info。回数は直近12ヶ月の月平均で、同じ検索数の言い換えは1つにまとめた。")

# ---- 追加4問（Q16・Q22〜Q24、検索の流れ） ----
def _paths(pp):
    """path_finderのファイルを「|」区切りで受け、同じ流れは1本にまとめる"""
    out=[];seen=set()
    for x in pp.split('|'):
        for p in load(x):
            t=tuple(p)
            if t not in seen: seen.add(t); out.append(list(p))
    return out
def _own(): return [k for k,b in DICT['brands'].items() if b.get('own')][0]
def _norm(w): return re.sub(r'\s','',w).lower()
def _seed_i(p):
    ss={_norm(w) for w in DICT['seeds']}
    return next((j for j,x in enumerate(p) if _norm(x) in ss),None)
def _theme(w):
    """ブランドを含まない語を、辞書の不安の分け方に当てる（上から1つ）"""
    w2=_norm(w)
    return next((k for k,ts in DICT['anxiety'].items() if any(_norm(t) in w2 for t in ts)),None)
def _kind(w):
    b=_brand_of(w); own=_own()
    if own in b: return '自社の語'
    if b: return '競合の名前'
    if _theme(w): return _theme(w)
    if any(_norm(t) in _norm(w) for t in DICT.get('product_search',[])): return '商品探し（おすすめ・比較）'
    if any(_norm(t) in _norm(w) for t in DICT.get('category_terms',[])+DICT['seeds']): return 'カテゴリの語'
    return 'その他'
def _src(pp): return '・'.join(os.path.basename(x).rsplit('_',1)[0].replace('path_','') for x in pp.split('|'))

def q16(pp):
    """自社の名前を検索する直前に、何が調べられているか（自社の名前の1つ前の語）"""
    P=_paths(pp); own=_own(); K=collections.Counter(); ex_=collections.defaultdict(collections.Counter); n=0; first=0
    for p in P:
        i=next((j for j,x in enumerate(p) if own in _brand_of(x)),None)
        if i is None: continue
        if i==0: first+=1; continue
        n+=1; w=p[i-1]; k=_kind(w); K[k]+=1; ex_[k][w]+=1
    head("自社の名前を検索する直前に、何が調べられているか")
    if n<10:
        print(f"- 自社の名前の前に語がある検索の流れが{n}本しかなく、言えるだけの材料がない。"); foot("path_finder。"); return
    r=K.most_common()
    print(f"- 自社（{own}）の名前の直前の語がわかる検索の流れは{f(n)}本。最も多い直前の語は「{r[0][0]}」（{r[0][1]/n*100:.0f}％）。")
    if len(r)>1: print("- 次いで"+"、".join(f"「{k}」（{c/n*100:.0f}％）" for k,c in r[1:3])+"。")
    print(f"- 直前の語は全部で{sum(len(c) for c in ex_.values())}種類。\n")
    print("| 直前に調べられていること | 流れ（本） | 割合 | 主な語 |\n|---|---:|---:|---|")
    for k,c in r: print(f"| {k} | {f(c)} | {c/n*100:.0f}％ | {' ／ '.join(f'{w}（{v}）' for w,v in ex_[k].most_common(3))} |")
    foot(f"path_finder（{_src(pp)}。同じ流れは1本にまとめた）。自社の名前が最初に出る位置の1つ前の語を、辞書で 競合の名前／自社の語／不安の分け方／商品探し／カテゴリの語／その他 に分けた。自社の名前で始まる流れ（{f(first)}本）は除いた。数えているのは流れの本数で、検索の回数ではない。")

def _after_seed(P):
    for p in P:
        i=_seed_i(p)
        if i is not None: yield p,i
def q22(pp):
    """カテゴリの検索から、自社まで届いている割合（カテゴリ語のあとに各社の名前が出る流れの割合と、届く道の数）"""
    P=_paths(pp); own=_own(); R=collections.Counter(); routes=collections.defaultdict(set); n=0
    for p,i in _after_seed(P):
        n+=1; seen=set()
        for j in range(i+1,len(p)):
            for b in _brand_of(p[j]):
                if b in seen: continue
                seen.add(b); R[b]+=1; routes[b].add(p[j-1] if j-1>i else '（カテゴリ語のすぐ後）')
    head("カテゴリの検索から、自社まで届いている割合")
    if n<30:
        print(f"- カテゴリ語のあとに続く検索の流れが{n}本しかなく、言えるだけの材料がない。"); foot("path_finder。"); return
    rows=R.most_common(); rank=[b for b,_ in rows]
    o=R[own]
    if o: print(f"- 「{DICT['seeds'][0]}」などカテゴリ語のあとに続く検索の流れ{f(n)}本のうち、自社（{own}）の名前まで届くのは{o/n*100:.1f}％（{f(o)}本）で、{rank.index(own)+1}番目。")
    else: print(f"- 「{DICT['seeds'][0]}」などカテゴリ語のあとに続く検索の流れ{f(n)}本の中に、自社（{own}）の名前まで届く流れはなかった。")
    print(f"- 最も届いているのは「{rows[0][0]}」（{rows[0][1]/n*100:.0f}％）。"+(f"自社に届く道（直前の語）は{len(routes[own])}通り、" if o else "")+f"{rows[0][0]}に届く道は{len(routes[rows[0][0]])}通り。")
    print("- 道が多いほど、いろいろな調べ方から届いている。\n")
    print("| ブランド | 届く流れ（本） | 割合 | 届く道（直前の語の数） |\n|---|---:|---:|---:|")
    for b,c in rows[:12]+([(own,o)] if own in rank[12:] else []): print(f"| {'**'+b+'**' if b==own else b} | {f(c)} | {c/n*100:.1f}％ | {len(routes[b])} |")
    foot(f"path_finder（{_src(pp)}。同じ流れは1本にまとめた）。辞書の起点語（seeds）が出る流れのうち、その後ろに各社の名前が出るものを数えた。1本の流れで同じ会社は1回。届く道は、その会社の名前の直前の語の種類の数。数えているのは流れの本数で、検索の回数ではない。")

def q23(pp):
    """カテゴリ語のあと、最初に探されるブランドはどれか（カテゴリ語の後で最初に出る会社の名前）"""
    P=_paths(pp); own=_own(); F=collections.Counter(); ex_=collections.defaultdict(collections.Counter); n=0; nob=0
    for p,i in _after_seed(P):
        n+=1
        hit=next(((j,_brand_of(p[j])) for j in range(i+1,len(p)) if _brand_of(p[j])),None)
        if not hit: nob+=1; continue
        j,bs=hit
        for b in bs: F[b]+=1; ex_[b][p[j]]+=1
    tot=sum(F.values())
    head("カテゴリ語のあと、最初に探されるブランドはどれか")
    if tot<30:
        print(f"- カテゴリ語のあとに会社の名前が出る検索の流れが{tot}本しかなく、言えるだけの材料がない。"); foot("path_finder。"); return
    r=F.most_common(); rk=[b for b,_ in r]
    print(f"- カテゴリ語のあとで最初に探される会社は「{r[0][0]}」が最も多い（{r[0][1]/tot*100:.0f}％）。次いで"+"、".join(f"「{b}」（{c/tot*100:.0f}％）" for b,c in r[1:3])+"。")
    print(f"- 自社（{own}）は"+(f"{F[own]/tot*100:.1f}％で{rk.index(own)+1}番目。" if F[own] else "最初に探される会社としては出てこない。"))
    print(f"- カテゴリ語のあとに続く流れ{f(n)}本のうち、会社の名前まで行かない流れは{nob/n*100:.0f}％。\n")
    print("| ブランド | 最初に探された流れ（本） | 割合 | 主な語 |\n|---|---:|---:|---|")
    for b,c in r[:12]+([(own,F[own])] if own in rk[12:] else []): print(f"| {'**'+b+'**' if b==own else b} | {f(c)} | {c/tot*100:.1f}％ | {' ／ '.join(f'{w}（{v}）' for w,v in ex_[b].most_common(2))} |")
    foot(f"path_finder（{_src(pp)}。同じ流れは1本にまとめた）。辞書の起点語のあと、最初に会社の名前が出た語を数えた。1語に2社の名前があるときは両方に数える。割合は、最初に会社の名前が出た流れの中での割合。数えているのは流れの本数で、検索の回数ではない。")

def q24(pp,minn=5):
    """どの悩みの検索が、自社ではなく競合に届いているか（悩み・不安の語のあとに最初に出る会社の名前）"""
    P=_paths(pp); own=_own(); M=collections.defaultdict(collections.Counter); N=collections.Counter(); ex_=collections.defaultdict(collections.Counter)
    for p in P:
        done=set()
        for i,w in enumerate(p):
            if _brand_of(w): continue
            t=_theme(w)
            if not t or t in done: continue
            nxt=next((_brand_of(p[j]) for j in range(i+1,len(p)) if _brand_of(p[j])),None)
            done.add(t); N[t]+=1; ex_[t][w]+=1
            if not nxt: M[t]['（会社の名前まで行かない）']+=1; continue
            for b in nxt: M[t]['自社' if b==own else b]+=1
    rows=[(t,c) for t,c in N.most_common() if c>=int(minn)]; small=[t for t,c in N.items() if c<int(minn)]
    head("どの悩みの検索が、自社ではなく競合に届いているか")
    if not rows:
        print("- 悩み・不安の語を含む検索の流れが少なく、言えるだけの材料がない。"); foot("path_finder。"); return
    def comp(t): return sum(c for k,c in M[t].items() if k not in ('自社','（会社の名前まで行かない）'))
    worst=max(rows,key=lambda r:comp(r[0])/r[1])
    top=lambda t:next((k for k,_ in M[t].most_common() if k not in ('自社','（会社の名前まで行かない）')),'―')
    print(f"- 競合に届く割合が最も高い悩みは「{worst[0]}」（{comp(worst[0])/worst[1]*100:.0f}％、最も多いのは{top(worst[0])}）。")
    ow=[(t,M[t]['自社']) for t,_ in rows if M[t]['自社']]
    print("- 自社に届いている悩みは"+("、".join(f"「{t}」（{c}本）" for t,c in ow) if ow else "なかった")+"。")
    print("- 悩みの語のあと、最初に出る会社の名前で数えた。\n")
    print("| 悩み・不安 | 流れ（本） | 競合に届く | 自社に届く | 会社まで行かない | 最も多い競合 | 主な語 |\n|---|---:|---:|---:|---:|---|---|")
    for t,c in rows: print(f"| {t} | {f(c)} | {comp(t)/c*100:.0f}％ | {M[t]['自社']/c*100:.0f}％ | {M[t]['（会社の名前まで行かない）']/c*100:.0f}％ | {top(t)} | {' ／ '.join(f'{w}（{v}）' for w,v in ex_[t].most_common(2))} |")
    if small: print(f"\n流れが{minn}本未満のため載せなかった悩み：{'、'.join(small)}")
    foot(f"path_finder（{_src(pp)}。同じ流れは1本にまとめた）。会社の名前を含まない語を辞書の不安の分け方に当て、そのあと最初に出る会社の名前を数えた。1本の流れで同じ悩みは1回。1語に2社の名前があるときは両方に数えるため、割合の合計が100％を超えることがある。数えているのは流れの本数で、検索の回数ではない。")

# ---- 追加2問（Q25・Q26、既存の答えの組み合わせ） ----
def _prev12(x):
    mv=x.get('monthly_volume') or []; return sum(m.get('total',0) for m in mv[-24:-12])/12 if len(mv)>=24 else 0
def _vmap(pkis):
    recs=[]
    for p in pkis.split('|'): recs+=load(p)
    return {x['keyword']:x for x in recs if x.get('monthly_volume')}
def _sum_words(ws,V):
    """語の直近12ヶ月と前の12ヶ月の月平均を足す（同じ数字の言い換えは1つ）"""
    seen=set(); a=b=0; got=[]
    for w in ws:
        x=V.get(w)
        if not x: continue
        key=(round(_avg12(x)),round(_prev12(x)))
        if key in seen: continue
        seen.add(key); a+=_avg12(x); b+=_prev12(x); got.append((_avg12(x),w))
    return a,b,sorted(got,reverse=True)
def _trend(a,b):
    if not b: return '判定できない'
    r=(a/b-1)*100
    return '伸び' if r>=10 else ('縮み' if r<=-10 else '横ばい')

def q25(pp,pkis,minw=10,minv=1000):
    """どのきっかけが伸びているか（Q19のきっかけの型ごとに、その言葉の関心の大きさを前の年と比べる）"""
    V=_vmap(pkis); TY=list(DICT.get('cep_types',{}).items()); cat_rx=DICT.get('cep_category_rx','')
    P=_paths(pp); pre=set()
    for p in P:
        i=_seed_i(p)
        if i: pre.update(x for x in p[:i] if not _brand_of(x))
    cand=set(V)|pre; rows=[]; small=[]
    for k,ts in TY:
        tn=[_norm(t) for t in ts]
        ws=[w for w in cand if not _brand_of(w) and not (cat_rx and re.search(cat_rx,w)) and any(t in _norm(w) for t in tn)]
        a,b,got=_sum_words(ws,V)
        if len(got)>=int(minw) and a>=float(minv): rows.append((k,a,b,got))
        else: small.append((k,len(got),a))
    head("どのきっかけが伸びているか")
    if not rows:
        print("- どのきっかけも、伸びを言えるだけの言葉と関心の大きさがなかった。"); foot("path_finder＋keyword_info。"); return
    rows.sort(key=lambda r:-((r[1]/r[2]-1) if r[2] else -9))
    up=[r for r in rows if _trend(r[1],r[2])=='伸び']; dn=[r for r in rows if _trend(r[1],r[2])=='縮み']
    print("- 前の年より伸びているきっかけは"+("、".join(f"「{r[0]}」（{pct((r[1]/r[2]-1)*100)}）" for r in up) if up else "なし")+"。")
    print("- 縮んでいるきっかけは"+("、".join(f"「{r[0]}」（{pct((r[1]/r[2]-1)*100)}）" for r in dn) if dn else "なし")+"。")
    print(f"- 伸び・縮みは前の年比±10％で分けた。言葉が{minw}語未満か月{f(float(minv))}回未満のきっかけは判定しない。\n")
    print("| きっかけ | 直近12ヶ月（月の回数） | 前の12ヶ月（月の回数） | 前年比 | 判定 | 根拠の言葉（語） | 主な語 |\n|---|---:|---:|---:|---|---:|---|")
    for k,a,b,got in rows: print(f"| {k} | {f(a)} | {f(b)} | {pct((a/b-1)*100 if b else None)} | {_trend(a,b)} | {len(got)} | {' ／ '.join(f'{w}（{f(v)}）' for v,w in got[:3])} |")
    if small: print("\n判定しなかったきっかけ："+"、".join(f"{k}（{n}語・月{f(a)}回）" for k,n,a in small))
    foot(f"きっかけの型は辞書の cep_types（Q19と同じ）。言葉は、カテゴリ語の検索の流れ（{_src(pp)}）でカテゴリ語より前に出た語と、関連語のうち型の言葉を含むもの。Q19と同じく、会社の名前と「{cat_rx}」を含む語は除いた（カテゴリそのものを調べている語は、きっかけに数えない）。回数は keyword_info の直近12ヶ月の月平均と、その前の12ヶ月の月平均。同じ検索数の言い換えは1つにまとめた。")

def q26(plist,pkis,pp):
    """優先して答えるべき悩みはどれか（悩みの大きさ・伸び・競合に届く割合を並べる）"""
    kw=load(plist); V=_vmap(pkis)
    st=[t for ts in (DICT.get('stores') or {}).values() for t in ts]; exr=DICT.get('anxiety_exclude_rx')
    W=collections.defaultdict(list)
    for w in kw:
        if _brand_of(w) or any(t in w.lower() for t in st) or (exr and re.search(exr,w)): continue
        for k,ts in DICT['anxiety'].items():
            if any(_norm(t) in _norm(w) for t in ts): W[k].append(w)
    S={k:_sum_words(ws,V) for k,ws in W.items()}
    P=_paths(pp); own=_own(); N=collections.Counter(); C=collections.Counter(); O=collections.Counter()
    for p in P:
        done=set()
        for i,w in enumerate(p):
            if _brand_of(w): continue
            t=_theme(w)
            if not t or t in done: continue
            done.add(t); N[t]+=1
            nxt=next((_brand_of(p[j]) for j in range(i+1,len(p)) if _brand_of(p[j])),None)
            if nxt:
                if own in nxt: O[t]+=1
                if any(b!=own for b in nxt): C[t]+=1
    tot=sum(a for a,_,_ in S.values()) or 1
    rows=[]
    for k in DICT['anxiety']:
        a,b,got=S.get(k,(0,0,[]))
        if not a: continue
        sh=a/tot*100; tr=_trend(a,b); cr=C[k]/N[k]*100 if N[k]>=5 else None
        big=sh>=100/len(DICT['anxiety']); comp=cr is not None and cr>=50; grow=tr=='伸び'
        lv='高' if big and (comp or grow) else ('中' if big or comp or grow else '低')
        rows.append((k,a,sh,b,tr,cr,O[k]/N[k]*100 if N[k]>=5 else None,N[k],lv,got))
    rows.sort(key=lambda r:({'高':0,'中':1,'低':2}[r[8]],-r[1]))
    head("優先して答えるべき悩みはどれか")
    hi=[r for r in rows if r[8]=='高']
    print("- 優先度が高い悩みは"+("、".join(f"「{r[0]}」" for r in hi) if hi else "なし")+"（関心が大きく、かつ競合に届いているか伸びている）。")
    if rows: print(f"- 関心が最も大きいのは「{max(rows,key=lambda r:r[1])[0]}」。"+("競合に最も届いているのは「"+max([r for r in rows if r[5] is not None],key=lambda r:r[5])[0]+"」。" if any(r[5] is not None for r in rows) else ""))
    print(f"- 関心が大きい＝悩み全体の平均（{100/len(DICT['anxiety']):.0f}％）以上、競合に届いている＝悩みのあとの流れの半分以上が競合の名前に進む、伸び＝前年比+10％以上。\n")
    print("| 悩み・不安 | 優先度 | 関心の大きさ（月の回数） | 悩み全体に占める割合 | 前年比 | 伸び | 競合に届く | 自社に届く | 流れ（本） | 主な語 |\n|---|---|---:|---:|---:|---|---:|---:|---:|---|")
    for k,a,sh,b,tr,cr,orr,n,lv,got in rows: print(f"| {k} | {lv} | {f(a)} | {sh:.0f}％ | {pct((a/b-1)*100 if b else None)} | {tr} | {'―' if cr is None else f'{cr:.0f}％'} | {'―' if orr is None else f'{orr:.0f}％'} | {n} | {' ／ '.join(f'{w}（{f(v)}）' for v,w in got[:2])} |")
    foot(f"悩みの大きさと伸びはQ3（q21）と同じ集計（関連語から会社名・申し込む場所の語を除き、辞書の不安の分け方に当てる→keyword_info、直近12ヶ月と前の12ヶ月の月平均）。競合・自社に届く割合はQ16（q24）と同じ集計（{_src(pp)}）。流れが5本未満の悩みは届く割合を出さない。優先度は、関心が大きく、かつ「競合に届いている」か「伸びている」なら高、どれか1つなら中、どれでもなければ低。")

# ---- ③ 消費者に何が見えているか（検索結果 serp。q28〜q32） ----
def _serps(pp):
    """serpのファイルを「|」区切りで受ける。{keyword, collected_at, data} の形（serp-save で作る）"""
    out=[]
    for x in pp.split('|'):
        d=json.load(open(x))
        if isinstance(d,list): d={'keyword':os.path.basename(x),'collected_at':'','data':d}
        out.append(d)
    return out
def _blocks(sp,t): return [b for b in sp['data'] if b.get('type')==t]
def _org(sp,n=10): return sorted([b for b in _blocks(sp,'organic_results') if b.get('position',99)<=n],key=lambda b:b['position'])
def _txt(o):
    if isinstance(o,str): return o
    if isinstance(o,list): return ' '.join(_txt(x) for x in o)
    if isinstance(o,dict): return ' '.join(_txt(v) for k,v in o.items() if k in ('snippet','list','text_blocks','title','question','answer','text'))
    return ''
def _site(b):
    """検索結果1件のサイトの種類（自社の公式／競合の公式／比較・ランキング／Q&A・掲示板 など）"""
    u=(b.get('url') or '').lower(); m=re.match(r'https?://([^/]+)',u); host=(m.group(1) if m else '').replace('www.','')
    own=_own(); ob=DICT['brands'][own]
    if ob.get('url') and ob['url'].lower() in u: return '自社の公式サイト',own
    if any(x in host for x in DICT.get('compare_domains',[])): return '比較・ランキング',None
    for k,ts in DOMTYPE.items():
        if any(t in u for t in ts):
            if k in ('SNS','動画') and own in _brand_of((b.get('site_name') or '')+' '+u): return '自社のSNS・動画',own
            return k,None
    if re.search(r'vet|animal-?hosp|dobutsu|doubutsu',host): return '医療機関・薬局',None
    for k,v in DICT['brands'].items():
        if v.get('url') and v['url'].lower() in u: return '競合の公式サイト',k
    nm=(b.get('site_name') or '')+' '+(b.get('title') or '')
    bs=[x for x in _brand_of(b.get('site_name') or '') if x!=own]
    if bs: return '競合の公式サイト',bs[0]
    if any(x in host for x in DICT.get('rival_domains',[])): return '競合の公式サイト',(b.get('site_name') or host)
    st=[t for ts in (DICT.get('stores') or {}).values() for t in ts]
    if any(t in nm.lower() for t in st) or re.search(r'docomo|au-|coop|kyosai|nifty',host): return '販売・代理店・通信会社',None
    return 'その他（メディア・個人・企業サイト）',None
def _when(sps): return '、'.join(sorted({(sp.get('collected_at') or '')[:10] for sp in sps if sp.get('collected_at')}))
def _aio_has(sp,names):
    t=_norm(' '.join(_txt(b) for b in _blocks(sp,'ai_overview')))
    return bool(t) and any(_norm(n) in t for n in names)
def _own_names():
    b=DICT['brands'][_own()]; return [_own()]+b.get('names',[])

def q28(pp):
    """主要な語の検索結果で、自社のサイトは何位に出ているか"""
    S=_serps(pp); own=_own(); rows=[]
    for sp in S:
        org=_org(sp,20); r=[b['position'] for b in org if _site(b)[0]=='自社の公式サイト']
        top=org[0] if org else None
        above=[ _site(b)[1] for b in org if _site(b)[0]=='競合の公式サイト' and (not r or b['position']<r[0])]
        aio=_blocks(sp,'ai_overview')
        rows.append((sp['keyword'],r[0] if r else None,(top.get('site_name') if top else '―'),len(set(above)),('出る' if _aio_has(sp,_own_names()) else '出ない') if aio else 'AIの答えなし'))
    head("主要な語の検索結果で、自社のサイトは何位に出ているか")
    inn=[x for x in rows if x[1] and x[1]<=10]
    print(f"- 調べた{len(rows)}語のうち、自社のサイトが上位10位に入るのは{len(inn)}語。"+("最も上は「"+min(inn,key=lambda x:x[1])[0]+f"」の{min(x[1] for x in inn)}位。" if inn else ""))
    out=[x for x in rows if not x[1] or x[1]>10]
    if out: print("- 上位10位に入らない語は"+"、".join(f"「{x[0]}」（{str(x[1])+'位' if x[1] else '20位以内になし'}）" for x in out)+"。")
    tp=collections.Counter(_site(_org(sp,1)[0])[0] for sp in S if _org(sp,1))
    print("- 1位のサイトの種類は"+"、".join(f"{k}（{c}語）" for k,c in tp.most_common())+"。\n")
    print("| 調べた語 | 自社の順位 | 1位のサイト | 自社より上の競合の公式（社数） | AIの答えに自社の名前 |\n|---|---:|---|---:|---|")
    for k,r,t,a,ai in rows: print(f"| {k} | {str(r)+'位' if r else '20位以内になし'} | {t} | {a} | {ai} |")
    foot(f"serp（Googleのスマホの検索結果、通常の検索結果の上位20件）。保存済みの結果で、収集日は{_when(S)}。順位は通常の検索結果の中の順位で、広告やAIの答えは数えない。")

def q29(pp,n=10):
    """検索結果の上位には、どんな種類のサイトが多いか"""
    S=_serps(pp); C=collections.Counter(); per=collections.defaultdict(collections.Counter); tot=0
    for sp in S:
        for b in _org(sp,int(n)):
            t,who=_site(b); C[t]+=1; tot+=1; per[t][who or b.get('site_name') or '']+=1
    head("検索結果の上位には、どんな種類のサイトが多いか")
    if not tot: print("- 検索結果がなかった。"); foot("serp。"); return
    r=C.most_common()
    print(f"- 調べた{len(S)}語の上位{n}件、計{tot}件のうち、最も多いのは「{r[0][0]}」（{r[0][1]/tot*100:.0f}％）。"+(f"次いで「{r[1][0]}」（{r[1][1]/tot*100:.0f}％）。" if len(r)>1 else ""))
    print(f"- 自社の公式サイトは{C['自社の公式サイト']}件（{C['自社の公式サイト']/tot*100:.0f}％）、競合の公式サイトは{C['競合の公式サイト']}件（{C['競合の公式サイト']/tot*100:.0f}％）。\n")
    print("| サイトの種類 | 件数 | 割合 | 主なサイト |\n|---|---:|---:|---|")
    for k,c in r: print(f"| {k} | {c} | {c/tot*100:.0f}％ | {'、'.join(h for h,_ in per[k].most_common(4))} |")
    foot(f"serp（通常の検索結果の上位{n}件）。収集日は{_when(S)}。種類はURLとサイト名から決めた（自社・競合は辞書のブランド、比較サイトは辞書の compare_domains）。")

def q30(pp):
    """検索結果の上位で、各社は何を伝えているか（各社の公式サイトのタイトル・抜粋に出る言葉）"""
    S=_serps(pp); G=[]
    for k,ts in DICT['anxiety'].items(): G.append(('悩み',k,ts))
    for k,v in (DICT.get('choice_conditions') or {}).items(): G.append(('選ぶ条件',k,(v.get('terms',v) if isinstance(v,dict) else v)))
    M=collections.defaultdict(collections.Counter); W=collections.defaultdict(collections.Counter); N=collections.Counter()
    for sp in S:
        for b in _org(sp,20):
            t,who=_site(b)
            if t not in ('自社の公式サイト','競合の公式サイト'): continue
            who=who or b.get('site_name'); N[who]+=1
            tx=_norm((b.get('title') or '')+' '+(b.get('snippet') or ''))
            for g,k,ts in G:
                hit=[x for x in ts if isinstance(x,str) and len(_norm(x))>=2 and _norm(x) in tx]
                if hit: M[who][k]+=1; W[who].update(hit)
    head("検索結果の上位で、各社は何を伝えているか")
    if not N: print("- 上位に自社・競合の公式サイトがなかった。"); foot("serp。"); return
    own=_own(); order=sorted(N,key=lambda x:(x!=own,-N[x]))
    for w in order[:3]:
        top=[k for k,_ in M[w].most_common(2)]
        print(f"- {w}：" + ("「"+"」「".join(top)+"」にふれている。" if top else "辞書の言葉は出てこない。"))
    print("- タイトルと抜粋に、辞書の悩み・選ぶ条件の言葉が出るかで見た。各社が書いた文で、消費者の声ではない。\n")
    print("| 会社 | 上位に出た件数 | ふれている内容（件数） | 出てきた言葉 |\n|---|---:|---|---|")
    for w in order: print(f"| {'**'+w+'**' if w==own else w} | {N[w]} | {'、'.join(f'{k}（{c}）' for k,c in M[w].most_common(4)) or '―'} | {'、'.join(x for x,_ in W[w].most_common(6)) or '―'} |")
    foot(f"serp（通常の検索結果の上位20件）のうち、自社・競合の公式サイトのタイトルと抜粋。収集日は{_when(S)}。内容の分け方は辞書の不安の分け方と選ぶ条件。")

def q31(pp):
    """「他の人はこちらも質問」にどんな質問が出て、その答えにどの会社が出てくるか"""
    S=_serps(pp); own=_own(); Q={}; 
    for sp in S:
        for b in _blocks(sp,'people_also_ask_for'):
            for it in b.get('items',[]):
                q=it.get('question','').strip()
                if not q: continue
                a=it.get('answer') or {}; ok=bool(a) and not a.get('is_failed')
                bs=_brand_of(_txt(a)) if ok else []
                e=Q.setdefault(q,{'kw':[],'b':set(),'ok':False}); e['kw'].append(sp['keyword']); e['b'].update(bs); e['ok']=e['ok'] or ok
    head("「他の人はこちらも質問」にどんな質問が出て、その答えにどの会社が出てくるか")
    if not Q: print("- 質問欄が出ていなかった。"); foot("serp。"); return
    C=collections.Counter(b for e in Q.values() for b in e['b'])
    wo=[q for q,e in Q.items() if own in e['b']]
    print(f"- 調べた{len(S)}語で、質問は{len(Q)}件。答えに名前が最も多く出る会社は"+("、".join(f"「{b}」（{c}件）" for b,c in C.most_common(3)) if C else "なし")+"。")
    print(f"- 自社の名前が出る答えは{len(wo)}件"+(f"（「{wo[0]}」など）。" if wo else "。"))
    nf=sum(1 for e in Q.values() if not e['ok'])
    print(f"- 答えの中身が取れた質問は{len(Q)-nf}件"+(f"（{nf}件は取得時に答えが表示されず、会社は数えていない）。" if nf else "。")+"\n")
    print("| 質問 | 出た語 | 答えに出る会社 | 自社 |\n|---|---|---|---|")
    for q,e in sorted(Q.items(),key=lambda x:(-len(x[1]['kw']),x[0])): print(f"| {q} | {'、'.join(dict.fromkeys(e['kw']))} | {('、'.join(sorted(e['b'],key=lambda b:b!=own)) or 'なし') if e['ok'] else '（答えが取れていない）'} | {'出る' if own in e['b'] else ('―' if e['ok'] else '？')} |")
    foot(f"serp の「他の人はこちらも質問」の質問と、その答え（AIの答え）。収集日は{_when(S)}。会社の名前は辞書のブランドで照合した。")

def q32(pp):
    """自社の名前で調べた人には、何が見えているか"""
    S=_serps(pp); own=_own()
    head("自社の名前で調べた人には、何が見えているか")
    for sp in S:
        org=_org(sp,10); ty=[(b['position'],)+_site(b)+(b.get('site_name') or '',) for b in org]
        mine=[x for x in ty if x[1]=='自社の公式サイト']; rv=[x for x in ty if x[1]=='競合の公式サイト']
        rev=[x for x in ty if x[1] in ('口コミサイト','Q&A・掲示板','比較・ランキング')]
        aio=_blocks(sp,'ai_overview'); paa=[it.get('question') for b in _blocks(sp,'people_also_ask_for') for it in b.get('items',[])]
        print(f"- 「{sp['keyword']}」：上位10件のうち自社の公式サイトは{len(mine)}件"+(f"（最上位は{mine[0][0]}位）" if mine else "")+f"、比較・口コミ・Q&Aのサイトは{len(rev)}件、競合の公式サイトは{len(rv)}件。")
        print(f"- AIの答えは"+("出ていて、"+("自社の名前がある。" if _aio_has(sp,_own_names()) else "自社の名前はない。") if aio else "出ていない。")+(f"質問欄には「{paa[0]}」など{len(paa)}件。" if paa else ""))
    print("\n| 調べた語 | 順位 | サイトの種類 | サイト名 |\n|---|---|---|---|")
    for sp in S:
        for b in _org(sp,10): t,w=_site(b); print(f"| {sp['keyword']} | {b['position']}位 | {t} | {b.get('site_name') or ''} |")
    for sp in S:
        paa=[it.get('question') for b in _blocks(sp,'people_also_ask_for') for it in b.get('items',[])]
        if paa: print(f"\n「{sp['keyword']}」の質問欄："+"／".join(paa))
    foot(f"serp（自社の名前で調べたときの、通常の検索結果の上位10件・AIの答え・質問欄）。収集日は{_when(S)}。")

def serp_save(raw,kw,at,out):
    """serp の取得ファイルを、調べた語と収集日つきの形で保存する"""
    json.dump({'keyword':kw,'collected_at':at,'data':json.load(open(raw))},open(out,'w'),ensure_ascii=False)
    print(out)

if __name__=='__main__':
    a=sys.argv[1:]; {'q1':lambda:q1(a[1],a[2]),'q2':lambda:q2(a[1],int(a[2]) if len(a)>2 else 100),'q3':lambda:q3(a[1],a[2],a[3]),'q4':lambda:q4(a[1],a[2],a[3] if len(a)>3 else ''),'q5':lambda:q5(a[1],a[2],a[3],a[4]),'filter':lambda:filt(a[1],a[2] if len(a)>2 else 50),'combos':combos,'spec':spec,'rivals':rivals,'cache-words':lambda:cache_words(a[1] if len(a)>1 else None),'build-cache':lambda:build_cache(*a[1:]),'q6':lambda:q6(a[1],a[2] if len(a)>2 else ''),'store-words':lambda:store_words(a[1]),'q7':lambda:q7(a[1]),'q8':lambda:q8(a[1],a[2] if len(a)>2 else 30),'q9':lambda:q9(a[1],a[2] if len(a)>2 else 30),'q10':lambda:q10(a[1]),'q11':lambda:q11(a[1],a[2] if len(a)>2 else None),'q12':lambda:q12(a[1]),'q13':lambda:q13(a[1]),'q14':lambda:q14(*a[1:]),'q15':lambda:q15(a[1]),'q17':lambda:q17(a[1],a[2] if len(a)>2 else 1000),'q18':lambda:q18(a[1]),'q19':lambda:q19(a[1],a[2] if len(a)>2 else 3),'q20':lambda:q20(a[1],a[2]),'q21':lambda:q21(a[1],a[2]),'q16':lambda:q16(a[1]),'q22':lambda:q22(a[1]),'q23':lambda:q23(a[1]),'q24':lambda:q24(a[1],a[2] if len(a)>2 else 5),'q25':lambda:q25(a[1],a[2]),'q28':lambda:q28(a[1]),'q29':lambda:q29(a[1],a[2] if len(a)>2 else 10),'q30':lambda:q30(a[1]),'q31':lambda:q31(a[1]),'q32':lambda:q32(a[1]),'serp-save':lambda:serp_save(a[1],a[2],a[3],a[4]),'q26':lambda:q26(a[1],a[2],a[3])}[a[0]]()
