#!/usr/bin/env python3
"""カテゴリ辞書の語が、LMの検索データのどの文脈で出たかを判定し、出どころを記録する。リポジトリの直下で使う。

  python3 tools/context.py judge <カテゴリ>           判定だけする → work/<カテゴリ>/文脈判定.md・文脈判定.json
  python3 tools/context.py apply <カテゴリ>           判定を辞書に書く（dict.json の word_sources、自社だけの語は案件の brand_terms へ移す）

決まり（2026-12-04 利用者が決定）
  カテゴリ特有と数える文脈（どれか1つ）：
    カテゴリ＋ … 語を含む検索語に、カテゴリ名（dict.json の category_rx）も入っている
    ブランド＋ … 語を含む検索語に、競合のブランド名・メーカー名（自社以外）が入っている
    経路上     … 経路で、カテゴリ名・競合ブランドの検索語より後に出た。または、カテゴリ名の検索語の2ステップ前までに出た
  検索数：上の文脈の検索語のうち、月の検索数（ads_metrics.volume_avg、なければ直近12か月の平均）が10以上のものだけを数える
  自社だけ：自社ブランド（projects/<案件>/brand.json の category がこのカテゴリの案件）と一緒にしか出ない語は、
            カテゴリの辞書から外し、案件の brand_terms に自社ブランドのIDで置く
  1文字の語は部分一致で当たりすぎるので、報告に印を付ける（判定はほかの語と同じ）
"""
import json, sys, os, glob, re, unicodedata, collections, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today().isoformat(); YM = TODAY[:7]
SECTIONS = ['anxiety', 'concerns_goals', 'choice_conditions', 'retention', 'after', 'combo_terms', 'keep_terms']
SPEC = ['カテゴリ＋', 'ブランド＋', '経路上']
MIN_VOL = 10
FLAT = '（一覧）'


def nz(s):
    return unicodedata.normalize('NFKC', str(s)).lower().replace(' ', '').replace('　', '')


def jsave(p, x):
    json.dump(x, open(p, 'w'), ensure_ascii=False, indent=1)
    open(p, 'a').write('\n')


def projects_of(c):
    out = []
    for p in sorted(glob.glob(f'{R}/projects/*/brand.json')):
        b = json.load(open(p))
        if b.get('category') == c:
            out.append((p.split('/')[-2], p, b))
    return out


def load(c):
    C = f'{R}/categories/{c}'
    D = json.load(open(C + '/dict.json'))
    # 自社（案件ごと）：表記 → (案件, 自社ブランドのID)
    own = {}
    for proj, _, b in projects_of(c):
        for e in b.get('own_entries') or [{"id": "own01", "name": b['own_brand'], "names": [b['own_brand']]}]:
            for n in [e['name']] + e.get('names', []):
                if len(nz(n)) >= 2:
                    own[nz(n)] = (proj, e.get('id', ''))
        own.setdefault(nz(b['own_brand']), (proj, ''))
    # 競合：辞書の brands・makers のうち、自社の表記と重ならないもの
    comp = {}
    for k, v in (D.get('brands') or {}).items():
        ns = [k] + v.get('names', []) + v.get('words', [])
        if any(nz(n) in own for n in ns if len(nz(n)) >= 2):
            continue
        for n in ns:
            if len(nz(n)) >= 2:
                comp[nz(n)] = v.get('id', k)
    for m in D.get('makers') or []:
        if len(nz(m)) >= 2 and nz(m) not in own:
            comp[nz(m)] = m
    for x in D.get('not_brands') or []:
        comp.pop(nz(x), None)
    rx = D.get('category_rx')
    crx = re.compile(rx) if rx else None
    cats = [nz(s) for s in D.get('seeds', [])]

    def is_cat(k):
        return bool(crx.search(k)) if crx else any(s in k for s in cats)

    # LMの検索語：検索数と経路
    vol, allkw, paths = {}, set(), []
    for p in sorted(glob.glob(C + '/data/*.json')):
        d = json.load(open(p))
        recs = d.get('records') if isinstance(d, dict) else d
        if not isinstance(recs, list) or not recs:
            continue
        if isinstance(recs[0], dict) and 'keyword' in recs[0]:
            for r in recs:
                a = r.get('ads_metrics') or {}
                v = a.get('volume_avg')
                if v is None and r.get('monthly_volume'):
                    mv = r['monthly_volume'][-12:]
                    v = sum(m.get('total', 0) for m in mv) / max(len(mv), 1)
                k = nz(r['keyword']); vol[k] = max(vol.get(k, 0), v or 0); allkw.add(k)
        elif isinstance(recs[0], str):
            allkw.update(nz(x) for x in recs)
        elif isinstance(recs[0], list):
            for q in recs:
                q = [nz(x) for x in q if isinstance(x, str)]
                paths.append(q); allkw.update(q)
    return C, D, own, comp, is_cat, vol, allkw, paths


def contexts(own, comp, is_cat0, allkw, paths):
    ownl = sorted((n for n in own if len(n) >= 3), key=len, reverse=True)  # 2文字の表記（豆鉄など）は「黒豆鉄分」に当たるので除かない

    def strip(k):  # 自社の表記を除いてから、カテゴリ名・競合を見る（「まめ鉄サプリ」をカテゴリ名と数えない）
        for n in ownl:
            k = k.replace(n, '')
        return k
    def is_cat(k): return is_cat0(strip(k))
    def has_comp(k): return any(n in strip(k) for n in comp)
    def has_own(k): return any(n in k for n in own)
    on_path, own_path = set(), set()
    for q in paths:
        anc = [i for i, k in enumerate(q) if is_cat(k) or has_comp(k)]
        cat = [i for i, k in enumerate(q) if is_cat(k)]
        ow = [i for i, k in enumerate(q) if has_own(k)]
        for i, k in enumerate(q):
            if any(a < i for a in anc) or any(i < c <= i + 2 for c in cat):
                on_path.add(k)
            elif any(o < i for o in ow):
                own_path.add(k)
    ctx = {}
    for k in allkw:
        if is_cat(k): ctx[k] = 'カテゴリ＋'
        elif has_comp(k): ctx[k] = 'ブランド＋'
        elif k in on_path: ctx[k] = '経路上'
        elif has_own(k) or k in own_path: ctx[k] = '自社'
        else: ctx[k] = '文脈なし'
    return ctx


def other_src(C):
    """LM以外の出どころの手がかり（候補の source から）"""
    p = C + '/candidates.json'
    items = json.load(open(p)).get('items', []) if os.path.exists(p) else []
    m = collections.defaultdict(set)
    for i in items:
        s = i.get('source', '')
        for key, lab in [('知恵袋', '知恵袋'), ('LPパーツDB', 'LP'), ('ポータル', 'ポータル'), ('マイベスト', 'ポータル')]:
            if key in s:
                m[nz(i.get('text', ''))].add(lab)
    return m


def judge(c, write=True):
    C, D, own, comp, is_cat, vol, allkw, paths = load(c)
    if not D.get('category_rx'):
        print('⚠ category_rx がない：カテゴリ名を seeds だけで判定する（甘くなる）')
    ctx = contexts(own, comp, is_cat, allkw, paths)
    osrc = other_src(C)
    rows = []
    for sec in SECTIONS:
        v = D.get(sec)
        if not v:
            continue
        for g, words in (v.items() if isinstance(v, dict) else [(FLAT, v)]):
            for w in dict.fromkeys(words):
                n = nz(w)
                hits = [k for k in allkw if n in k]
                ok = [k for k in hits if vol.get(k, 0) >= MIN_VOL]
                cs = collections.Counter(ctx[k] for k in ok)
                spec = [s for s in SPEC if cs[s]]
                ownids = sorted({own[o] for k in ok if ctx[k] == '自社' for o in own if o in k})
                if spec: lev = 'カテゴリ特有'
                elif cs['自社']: lev = '自社だけ'
                elif ok: lev = '文脈外'
                elif hits: lev = '検索数10未満・未取得'
                else: lev = 'LMになし'
                src = (['lm'] if spec else []) + sorted({s for t, ss in osrc.items() if n in t for s in ss})
                ex = sorted((k for k in ok if ctx[k] in spec + ['自社']), key=lambda k: -vol.get(k, 0))[:3]
                rows.append(dict(sec=sec, g=g, w=w, lev=lev, ctx=spec, cs=dict(cs), src=src, own=ownids, ex=ex, one=len(n) <= 1))
    out = f'{R}/work/{c}'; os.makedirs(out, exist_ok=True)
    jsave(out + '/文脈判定.json', rows)
    if write:
        report(c, D, rows, ctx, vol, own, out)
    return C, D, rows


def report(c, D, rows, ctx, vol, own, out):
    kc = collections.Counter(ctx.values())
    lc = collections.Counter(r['lev'] for r in rows)
    L = [f'# 文脈判定：{D.get("category", c)}（{c}）', '', f'- 判定日：{TODAY}',
         f'- カテゴリ名：`{D.get("category_rx") or "seeds"}`／自社の表記：{len(own)}語／検索数：月{MIN_VOL}以上',
         *([] if D.get('category_rx') else ['- ⚠ category_rx がないので、カテゴリ名は seeds だけで判定している（甘くなる）。dict.json に category_rx を足すか、プロセス1の conf から from-kwdb で作る']),
         f'- LMの検索語 {len(ctx)}語の文脈：' + '、'.join(f'{k} {kc[k]}' for k in SPEC + ['自社', '文脈なし']),
         f'- 検索数{MIN_VOL}以上の検索語：{sum(1 for k in ctx if vol.get(k, 0) >= MIN_VOL)}語', '',
         '## 語の判定', '', '| 判定 | 語数 | 辞書での扱い |', '|---|---|---|']
    use = {'カテゴリ特有': 'LM由来（src に lm）', '自社だけ': '案件の brand_terms へ移す', '文脈外': 'LM以外（lm を付けない）',
           '検索数10未満・未取得': 'LM以外（lm を付けない）', 'LMになし': 'LM以外（lm を付けない）'}
    L += [f'| {k} | {lc[k]} | {use[k]} |' for k in use] + ['']
    L += ['## 分類ごと', '', '| 区分 | 分類 | 特有 | 自社だけ | それ以外 | 主な文脈 |', '|---|---|---|---|---|---|']
    for (sec, g), rr in groupby(rows):
        c2 = collections.Counter(r['lev'] for r in rr)
        oc = collections.Counter(s for r in rr for s in r['ctx'])
        L.append(f'| {sec} | {g} | {c2["カテゴリ特有"]} | {c2["自社だけ"]} | {len(rr) - c2["カテゴリ特有"] - c2["自社だけ"]} | ' + '・'.join(f'{k}{v}' for k, v in oc.most_common(3)) + ' |')
    for lev, title in [('自社だけ', '自社ブランドとだけ一緒に出た語（案件へ移す）'), ('文脈外', '検索数はあるが3つの文脈のどれでもない語'),
                       ('検索数10未満・未取得', '文脈はあるが検索数が10未満・取れていない語'), ('LMになし', 'LMに出てこない語')]:
        rr = [r for r in rows if r['lev'] == lev]
        L += ['', f'## {title}（{len(rr)}語）', '', '| 区分 | 分類 | 語 | LM以外の出どころ | 例 |', '|---|---|---|---|---|']
        L += [f'| {r["sec"]} | {r["g"]} | {r["w"]} | {"・".join(s for s in r["src"] if s != "lm") or "記録なし"} | {" / ".join(r["ex"])} |' for r in rr]
    rr = [r for r in rows if r['one']]
    L += ['', f'## 1文字の語（部分一致で当たりすぎる。{len(rr)}語）', '', '| 区分 | 分類 | 語 | 判定 | 例 |', '|---|---|---|---|---|']
    L += [f'| {r["sec"]} | {r["g"]} | {r["w"]} | {r["lev"]} | {" / ".join(r["ex"])} |' for r in rr]
    open(out + '/文脈判定.md', 'w').write('\n'.join(L) + '\n')
    print(out + '/文脈判定.md', dict(lc))


def groupby(rows):
    g = {}
    for r in rows:
        g.setdefault((r['sec'], r['g']), []).append(r)
    return g.items()


def apply(c):
    C, D, rows = judge(c)
    projs = {p: (path, b) for p, path, b in projects_of(c)}
    moved = collections.Counter()
    ws = {}
    for r in rows:
        if r['lev'] == '自社だけ':
            sec, g, w = r['sec'], r['g'], r['w']
            v = D[sec]
            if isinstance(v, dict):
                v[g] = [x for x in v[g] if x != w]
            else:
                D[sec] = [x for x in v if x != w]
            # 同じ案件で自社のIDが複数当たったら（例：レピール＋まめ鉄）、商品（type＝商品）を優先して1つにする
            pick = {}
            for proj, oid in r['own'] or [(next(iter(projs)), '')]:
                ents = {e.get('id'): e for e in projs[proj][1].get('own_entries', [])}
                cur = pick.get(proj)
                if cur is None or (ents.get(oid, {}).get('type') == '商品' and ents.get(cur, {}).get('type') != '商品'):
                    pick[proj] = oid
            for proj, oid in pick.items():
                b = projs[proj][1]
                key = oid or 'own'
                bt = b.setdefault('brand_terms', {}).setdefault(key, {}).setdefault(sec, {})
                lst = bt.setdefault(g, [])
                if w not in lst:
                    lst.append(w)
                moved[proj] += 1
            continue
        e = {"src": r['src']}
        if r['ctx']:
            e.update(ctx=r['ctx'], checked=YM)
        ws.setdefault(r['sec'], {}).setdefault(r['g'], {})[r['w']] = e
    D['word_sources'] = ws
    D['word_sources_rule'] = (f'{TODAY} 決定：src に lm が付くのは、カテゴリ名と一緒・競合ブランドと一緒・経路上（後、またはカテゴリ名の2ステップ前まで）の'
                              f'検索語で、月の検索数{MIN_VOL}以上のものに出た語。自社ブランドとだけ一緒に出た語は案件の brand_terms に置く。tools/context.py')
    jsave(C + '/dict.json', D)
    for proj, (path, b) in projs.items():
        jsave(path, b)
    print('dict.json に word_sources を書いた。案件へ移した語：', dict(moved))
    # 育ち具合を記録する（2026-12-04 利用者が決定：毎回残す）
    import dictionary as dc
    lc = collections.Counter(r['lev'] for r in rows)
    n = sum(lc.values()) - lc['自社だけ']
    dc.metric(c, '文脈判定：LM由来（カテゴリ特有）の語', f'{lc["カテゴリ特有"]}/{n}語',
              f'自社だけで案件へ移した{lc["自社だけ"]}語・検索数10未満{lc["検索数10未満・未取得"]}語・LMになし{lc["LMになし"]}語（tools/context.py）')


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ('judge', 'apply'):
        sys.exit(__doc__)
    judge(a[1]) if a[0] == 'judge' else apply(a[1])
