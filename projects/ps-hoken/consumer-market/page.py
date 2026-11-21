import json,html
R=json.load(open('result.json'))
rows=[r for r in R['rows']]
def bars(items,label_key,val_key,tag=None,W=520):
    mx=max(i[val_key] for i in items) or 1; h=34; out=[f'<svg viewBox="0 0 {W} {len(items)*h+8}" role="img">']
    for k,i in enumerate(items):
        y=k*h; w=max(2,(W-150)*i[val_key]/mx)
        col='var(--acc)' if k==0 else 'var(--bar)'
        out.append(f'<text x="0" y="{y+13}" class="lbl">{html.escape(i[label_key])}</text>')
        out.append(f'<rect x="0" y="{y+18}" width="{w:.0f}" height="11" rx="3" fill="{col}"><title>{html.escape(i[label_key])}：月{round(i[val_key]):,}</title></rect>')
        if tag and tag(i): out.append(f'<text x="{w+8:.0f}" y="{y+28}" class="tag">{tag(i)}</text>')
    out.append('</svg>'); return ''.join(out)
def trend(i):
    y=i.get('yoy')
    if y is None: return ''
    return '伸びている' if y>10 else '縮んでいる' if y<-10 else ''
need=[r for r in rows if r['vol']>0]
alts=[{'n':'共済（日本ペット共済）','v':0,'note':'経路にだけ出た'},]
ALT=[{'n':'医療費控除・確定申告','v':381},{'n':'クラウドファンディング・支援','v':268},{'n':'ローン・分割','v':92}]
ev_need=''.join(f"<tr><td>{html.escape(r['name'])}</td><td class=num>{round(r['vol']):,}</td><td class=num>{('%+d％'%round(r['yoy'])) if r['yoy'] is not None else '―'}</td><td class=num>{r['n']}</td><td>{html.escape(' ／ '.join(r['top'][:3]))}</td></tr>" for r in need)
paths=[['猫耳聞こえない','猫 聴力 検査 費用','ペット保険'],['スコティッシュ フォールド 骨軟骨 異形成症','スコティッシュ骨軟骨異形成症保険','ペット保険'],['犬 乳歯遺残','犬乳歯遺残 保険','ペット保険'],['日本ペット共済','日本ペット 共済 対象外','ペット保険']]
flow=''.join('<div class="flow">'+'<span class="arr">→</span>'.join(f'<span class="node{" end" if j==len(p)-1 else ""}">{html.escape(w)}</span>' for j,w in enumerate(p))+'</div>' for p in paths)
pre=dict(R['pre'])
H=f'''<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>PS保険｜お客さまから見た市場（案）</title><style>
:root{{--ink:#1d2433;--sub:#5b6474;--line:#e3e6ec;--bg:#f6f7f9;--card:#fff;--acc:#0f7b6c;--acc-soft:#e3f2ef;--bar:#9fb3c8;--own:#e0742b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"Hiragino Sans","Noto Sans JP","Yu Gothic",system-ui,sans-serif;line-height:1.7;font-size:15px}}
.wrap{{max-width:1040px;margin:0 auto;padding:28px 20px 80px}}.kicker{{font-size:12px;letter-spacing:.08em;color:var(--acc);font-weight:700}}
h1{{font-size:26px;margin:2px 0 4px}}.meta{{font-size:13px;color:var(--sub)}}
.def{{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:20px 0}}.def>div{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px}}
.def .on{{border-color:var(--acc);background:var(--acc-soft)}}.def h3{{margin:0 0 6px;font-size:13px;color:var(--sub)}}.def p{{margin:0;font-weight:700;font-size:17px}}.def small{{display:block;color:var(--sub);font-weight:400;font-size:13px;margin-top:6px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;margin-bottom:16px;overflow:hidden}}.body{{padding:20px 22px}}
.qline{{font-size:13px;color:var(--sub)}}.qline b{{background:var(--acc);color:#fff;border-radius:6px;padding:0 7px;margin-right:6px;font-size:12px}}
.headline{{font-size:19px;font-weight:700;line-height:1.5;margin:6px 0 14px}}.grid{{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:22px}}
@media(max-width:760px){{.grid,.def{{grid-template-columns:1fr}}}}
.axis{{font-size:12px;font-weight:600;margin-bottom:6px}}svg{{width:100%;height:auto}}.lbl{{font-size:12.5px;fill:var(--ink)}}.tag{{font-size:11px;fill:var(--own);font-weight:700}}
.legend{{font-size:11.5px;color:var(--sub);margin-top:4px}}.points h4{{font-size:12px;color:var(--sub);margin:0 0 6px}}.points ul{{margin:0;padding-left:1.1em}}.points li{{margin-bottom:6px;font-size:14px}}
.flow{{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 10px;font-size:13px}}.node{{background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:3px 9px}}.node.end{{background:var(--acc-soft);border-color:var(--acc);font-weight:700}}.arr{{color:var(--sub)}}
details{{border-top:1px dashed var(--line);background:#fafbfc}}summary{{cursor:pointer;padding:11px 22px;font-size:13px;color:var(--acc);font-weight:600}}.ev{{padding:4px 22px 18px;font-size:12.5px}}
table{{border-collapse:collapse;width:100%;margin:4px 0 12px}}th,td{{border-bottom:1px solid var(--line);padding:5px 7px;text-align:left;vertical-align:top}}th{{background:#f1f3f6;color:var(--sub);font-weight:600}}td.num{{text-align:right;white-space:nowrap}}
.note{{color:var(--sub);font-size:12.5px}}.pos{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 20px;font-size:14px}}.pos h2{{font-size:15px;margin:0 0 8px}}
footer{{margin-top:30px;font-size:12px;color:var(--sub)}}
</style></head><body><div class="wrap">
<div class="kicker">お客さまの関心でわかること（案）</div><h1>PS保険｜お客さまから見た市場</h1>
<div class="meta">カテゴリ：ペット保険　｜　データ：ListeningMind（2026-11 時点）</div>
<div class="def"><div><h3>商品から見た市場</h3><p>ペット保険</p><small>保険の種類・保険会社・補償内容で市場を区切る</small></div>
<div class="on"><h3>お客さまから見た市場</h3><p>ペットの病気やけがの費用に、どう備え、どう払うか</p><small>症状・治療費・動物病院への悩みから市場を区切り直す。ペット保険はその中の手段のひとつ</small></div></div>

<section class="card"><div class="body"><div class="qline"><b>1</b>ペット保険の外側に、どんな悩みのまとまりがあるか</div>
<div class="headline">悩みの中心は、病気・けがごとの治療費。「動物病院は高いのでは」という関心は伸びている。</div>
<div class="grid"><div><div class="axis">横軸：関心の大きさ（最も大きいまとまり＝最長）</div>{bars(need,'name','vol',trend)}
<div class="legend">オレンジの文字は前の年より伸びている／縮んでいるまとまり。治療費・動物病院の費用の言葉から集めた範囲。</div></div>
<div class="points"><h4>わかったこと</h4><ul>
<li>最も大きいのは、FIP・腎臓病・歯周病など、病気やけがごとの治療費。ただし前の年より小さくなっている。</li>
<li>「払えない」「100万」など、高額の治療費への不安も大きい。</li>
<li>「動物病院 高い」「ボッタクリ」など、動物病院の値段への疑問は前の年より伸びている。</li>
<li>ペット保険そのものへの関心は、これらの悩みのまとまりを合わせたものより、ずっと大きい。</li></ul></div></div></div>
<details><summary>根拠を見る（実際の数値と言葉）</summary><div class="ev"><table><tr><th>悩みのまとまり</th><th>月平均（直近12ヶ月）</th><th>前年比</th><th>語の数</th><th>主な語</th></tr>{ev_need}
<tr><td>（参考）ペット保険の言葉</td><td class=num>{round(R['catV']):,}</td><td class=num>{'%+d％'%round((R['catV']/R['catP']-1)*100)}</td><td class=num>―</td><td>保存した検索数（保険会社の名前を含む）</td></tr></table>
<p class="note">悩みの側は「動物病院 費用」「犬 治療費」「猫 治療費」「ペット 医療費」「犬 手術 費用」「猫 手術 費用」「動物病院 高い」「犬 病院代」の8語から集めた関連語と、「ペット保険」の検索の流れに出た語（{sum(r['n'] for r in need)}語、言い換えは1つに）。まとまりは上から順に1つだけに分けた（辞書には未登録＝未確認）。</p></div></details></section>

<section class="card"><div class="body"><div class="qline"><b>2</b>ペット保険を探す前に、何を探しているか</div>
<div class="headline">ペット保険はいきなり探されることが多い。その前に探されるのは、特定の症状や病気と、「その病気に保険は使えるか」。</div>
<div class="grid"><div><div class="axis">検索の流れの例（左から右へ）</div>{flow}</div>
<div class="points"><h4>わかったこと</h4><ul>
<li>「ペット保険」の検索の流れの多くは、「ペット保険」から始まっている。</li>
<li>前に別の言葉がある流れでは、保険の言葉（いらない・やめた理由など）に次いで、耳が聞こえない・骨軟骨異形成症・乳歯遺残などの症状や病気が多い。</li>
<li>症状の言葉のあとに「〇〇 保険」が続き、ペット保険へ進む流れがある。</li>
<li>「日本ペット共済」と「対象外」を探したあとに、ペット保険へ進む流れもある。</li></ul></div></div></div>
<details><summary>根拠を見る（実際の数値と言葉）</summary><div class="ev"><table><tr><th>ペット保険の前に出た言葉の種類</th><th>出た回数</th></tr>{''.join(f"<tr><td>{html.escape(k)}</td><td class=num>{c}</td></tr>" for k,c in R['pre'])}</table>
<p class="note">path_finder（「ペット保険」を含む検索の流れ {R['npaths']}本）。「ペット保険」の前に言葉がある流れは {R['npre']}本。</p></div></details></section>

<section class="card"><div class="body"><div class="qline"><b>3</b>治療費の負担に、保険のほかにどんな手段が探されているか</div>
<div class="headline">保険のほかに、共済・医療費控除・クラウドファンディング・ローンが、治療費の負担と一緒に探されている。</div>
<div class="grid"><div><div class="axis">横軸：関心の大きさ（最も大きい手段＝最長）</div>{bars([{'n':a['n'],'v':a['v']} for a in ALT],'n','v')}
<div class="legend">共済は検索の流れにだけ出た（関心の量は未取得）。</div></div>
<div class="points"><h4>わかったこと</h4><ul>
<li>保険のほかの手段では、医療費控除・確定申告への関心が最も大きい。</li>
<li>クラウドファンディング・支援、ローン・分割も探されている。</li>
<li>お客さまから見ると、保険会社だけでなく、これらの手段も比べる相手になりうる。</li></ul></div></div></div>
<details><summary>根拠を見る（実際の数値と言葉）</summary><div class="ev"><table><tr><th>手段</th><th>月平均（直近12ヶ月）</th><th>主な語</th></tr>
<tr><td>医療費控除・確定申告</td><td class=num>381</td><td>ペット 医療費控除 ／ 犬の治療費 確定申告</td></tr><tr><td>クラウドファンディング・支援</td><td class=num>268</td><td>クラウド ファン ディング 犬治療費 ／ ペット 医療費 補助</td></tr><tr><td>ローン・分割</td><td class=num>92</td><td>ペット 医療費 ローン ／ 猫治療費分割</td></tr><tr><td>共済</td><td class=num>―</td><td>日本ペット共済 ／ 日本ペット 共済 対象外（検索の流れ {78}本に出た）</td></tr></table></div></details></section>

<div class="pos"><h2>このページの位置づけ（案）</h2>
<ul style="margin:0;padding-left:1.1em"><li>お客さまの関心レポートの最初に置き、市場をお客さまの言葉で定義し直す。今のQ1〜Q18（伸び・競合・不安・AIの答え）は、この下で「ペット保険」という手段の中を見る問いにする。</li>
<li>カテゴリ辞書の中心に「悩みのまとまり」を置き、起点語に悩みの言葉（治療費・動物病院の費用など）を加える。</li>
<li>LMの呼び出しは3回（検索の流れ・悩みの関連語・検索数）。</li>
<li>見えるのは検索にたどり着いた悩みだけ。悩みの側は8つの起点語の範囲なので、実際より小さく出る。</li></ul></div>
<footer>関心の大きさは、Googleで調べられた回数（ListeningMind）をもとにした指標。</footer>
</div></body></html>'''
open('index.html','w').write(H); print('ok')
