#!/usr/bin/env python3
"""未確認の候補（candidates.json の items）を、手元のLMデータで自動判定する。リポジトリの直下で使う。

  python3 tools/autojudge.py <カテゴリ|all> [--apply]
    判定の一覧を work/autojudge_<日付>.md に出す。--apply で status を書き、自動採用のブランドを dict.json の brands に足す。

判定（2026-12-04 利用者が「自動判定する」と決定）
  ブランド（kind=brand）
    自動NG   … 自社の表記／not_brands にある／利用者が確認で外したと source にある
    自動OK   … すでに brands にある（反映済み）。または、名前を含む検索語（自社の表記を含む語は除く）が、カテゴリ名と一緒・経路上（tools/context.py と同じ決まり）で月10以上ある → brands に足す（競合の種別は未定）
    自動保留 … カテゴリにLMデータがない／カテゴリの文脈で検索されていない／複数のブランドをまとめた候補／販売店・代理店の可能性
  語（kind=unmatched で1語）
    自動OK   … カテゴリ特有（LM由来）、または出どころが LP・知恵袋 の語（LM以外）。入れる分類は人が決める（分類待ち）
    自動保留 … 自社ブランドの語・自社ブランドとだけ一緒に出る語／LMにも出どころの記録にもない語／複数語の一覧
  文で書かれた候補（theme・other・exclude・label）は自動保留（人の判断が要る）
"""
import json, sys, os, glob, re, datetime, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import context as cx

R = cx.R; TODAY = datetime.date.today().isoformat()


def names_of(text):
    t = re.split(r'[｜|]', text)[0]
    t = re.sub(r'（[^）]*『[^）]*）', '', t)  # 『…』の例の注記は除く
    main = re.sub(r'（.*?）', '', t).strip()
    inner = re.findall(r'（(.*?)）', t)
    out = [main]
    for s in inner:
        s = s.replace('表記：', '')
        out += [x.strip() for x in re.split(r'[・、,]', s) if x.strip()]
    return [x for x in dict.fromkeys(out) if len(cx.nz(x)) >= 2], ('・' in main or '、' in main)


def judge_cat(c):
    C = f'{R}/categories/{c}'
    p = C + '/candidates.json'
    x = json.load(open(p))
    if 'items' not in x:
        return None
    pend = [i for i in x['items'] if not str(i.get('status', '')).startswith(('OK', 'NG', '自動'))]
    if not pend:
        return []
    _, D, own, comp, is_cat, vol, allkw, paths = cx.load(c)
    has_data = bool(vol)
    ctx = cx.contexts(own, comp, is_cat, allkw, paths) if has_data else {}
    rows = {r['w']: r for r in (cx.judge(c, write=False)[2] if has_data else [])}
    known = {cx.nz(n) for k, v in (D.get('brands') or {}).items() for n in [k] + v.get('names', [])}
    notb = {cx.nz(n) for n in D.get('not_brands') or []}
    osrc = cx.other_src(C)
    res = []
    for i in pend:
        k, t, src = i['kind'], i['text'], i.get('source', '')
        st, why, add = '自動保留', '', None
        if k == 'brand':
            ns, multi = names_of(t)
            nn = [cx.nz(n) for n in ns]
            if any(n in own for n in nn):
                st, why = '自動NG', '自社の表記'
            elif any(n in known for n in nn):
                st, why = '自動OK', 'すでに brands にある（反映済み）'
            elif any(n in notb for n in nn):
                st, why = '自動NG', 'not_brands にある'
            elif re.search(r'利用者の確認で.*外した|競合に入れず', src):
                st, why = '自動NG', '利用者が確認で競合から外した（source の記録）'
            elif re.search(r'販売|代理店|役割', t):
                why = '販売店・代理店の可能性がある。競合か販売かの役割の判定が要る'
            elif multi:
                why = '複数のブランドをまとめた候補。1つずつに分けて判定が要る'
            elif not has_data:
                why = 'このカテゴリにLMの検索データがない'
            else:
                hits = [kw for kw in allkw if any(n in kw for n in nn) and vol.get(kw, 0) >= cx.MIN_VOL]
                good = [kw for kw in hits if ctx.get(kw) in ('カテゴリ＋', '経路上') and not any(o in kw for o in own)]  # 自社の表記を含む語は根拠にしない
                if good:
                    st = '自動OK'
                    why = f'カテゴリの文脈で検索されている（{len(good)}語。例：{" / ".join(sorted(good, key=lambda z: -vol.get(z, 0))[:2])}）。競合の種別は未定'
                    add = (ns[0], ns)
                elif hits:
                    why = f'検索はされているがカテゴリの文脈ではない（{len(hits)}語）'
                else:
                    why = 'LMの検索語に出てこない'
        elif k == 'unmatched':
            if any(o in cx.nz(t) for o in own) if has_data else False:
                why = '自社ブランドの語。案件の brand_terms か own_entries の候補'
            elif t.count(' ') >= 2:
                why = '検索語そのもの（辞書の語ではない）。表記の当たり方の直しなら人の判断が要る'
            elif '、' in t or len(t) > 30:
                why = '複数語の一覧。語ごとに分けて判定が要る'
            else:
                n = cx.nz(t)
                r = rows.get(t)
                if r is None and has_data:  # 辞書にない語なので、ここで判定する
                    hits = [kw for kw in allkw if n in kw and vol.get(kw, 0) >= cx.MIN_VOL]
                    cs = collections.Counter(ctx[kw] for kw in hits)
                    spec = [s for s in cx.SPEC if cs[s]]
                    lev = 'カテゴリ特有' if spec else ('自社だけ' if cs['自社'] else '')
                else:
                    lev = r['lev'] if r else ''
                o = sorted(osrc.get(n, set())) or (['LP'] if 'LPパーツDB' in src or '事業者側DB' in src else []) + (['知恵袋'] if '知恵袋' in src else [])
                if lev == 'カテゴリ特有':
                    st, why = '自動OK', 'LM由来（カテゴリ特有）。入れる分類は人が決める（分類待ち）'
                elif lev == '自社だけ':
                    why = '自社ブランドとだけ一緒に検索される。案件の brand_terms の候補'
                elif o:
                    st, why = '自動OK', f'LM以外（{"・".join(o)}）。入れる分類は人が決める（分類待ち）'
                else:
                    why = 'LMにも、LM以外の出どころの記録にもない'
        else:
            why = '文で書かれた候補。人の判断が要る'
        res.append(dict(item=i, st=st, why=why, add=add))
    return res


def apply_cat(c, res):
    C = f'{R}/categories/{c}'
    p = C + '/candidates.json'; x = json.load(open(p))
    D = json.load(open(C + '/dict.json')); bs = D.setdefault('brands', {})
    used = {v.get('id') for v in bs.values() if isinstance(v, dict)}
    by = {id(r['item']): r for r in res}
    for i in x['items']:
        for r in res:
            if r['item'] == i:
                i['status'] = f'{r["st"]}（{TODAY}）'; i['auto_reason'] = r['why']
                if r['add']:
                    name, ns = r['add']
                    k = 1
                    while f'b{k:03d}' in used: k += 1
                    bs[name] = {"words": [ns[0].lower()], "names": ns, "id": f'b{k:03d}', "note": f'{TODAY} 自動判定で採用。競合の種別は未定'}
                    used.add(f'b{k:03d}')
                break
    cx.jsave(p, x); cx.jsave(C + '/dict.json', D)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cats = [p.split('/')[-2] for p in sorted(glob.glob(f'{R}/categories/*/candidates.json'))] if a[0] == 'all' else [a[0]]
    L = [f'# 候補の自動判定（{TODAY}）', '']
    tot = collections.Counter(); other_fmt = []
    for c in cats:
        res = judge_cat(c)
        if res is None:
            other_fmt.append(c); continue
        if not res:
            continue
        cnt = collections.Counter(r['st'] for r in res); tot.update(cnt)
        L += [f'## {c}（{len(res)}件：' + '、'.join(f'{k} {v}' for k, v in sorted(cnt.items())) + '）', '', '| 判定 | 種類 | 候補 | 理由 |', '|---|---|---|---|']
        L += [f'| {r["st"]} | {r["item"]["kind"]} | {r["item"]["text"][:60]} | {r["why"]} |' for r in res] + ['']
        if '--apply' in a:
            apply_cat(c, res)
            import dictionary as dc
            dc.metric(c, '候補の自動判定', '、'.join(f'{k} {v}' for k, v in sorted(cnt.items())), 'tools/autojudge.py')
    L[1:1] = ['合計：' + '、'.join(f'{k} {v}' for k, v in sorted(tot.items())), '',
              f'別の形式の候補ファイル（brands_hold など。自動判定の対象外）：{len(other_fmt)}カテゴリ', '']
    os.makedirs(f'{R}/work', exist_ok=True)
    out = f'{R}/work/autojudge_{TODAY}.md'; open(out, 'w').write('\n'.join(L) + '\n')
    print(out, dict(tot))
