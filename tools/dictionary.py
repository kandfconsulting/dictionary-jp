#!/usr/bin/env python3
"""カテゴリ辞書の道具。リポジトリの直下で使う。

  python3 tools/dictionary.py find <語>                          語に合うカテゴリを探す（辞書→体系の場所→マイベストの早見表）
  python3 tools/dictionary.py new <カテゴリ> <カテゴリ名>          新しいカテゴリの雛形を作る
  python3 tools/dictionary.py compose <カテゴリ> [<案件>]          lmq.py 用の辞書を work/ に組み立て、パスを出す
  python3 tools/dictionary.py add <カテゴリ> <種類> <内容> <出どころ>  候補を1件足す（同じ内容は足さない）
  python3 tools/dictionary.py from-lmq <カテゴリ> <lmqの出力.md> <出どころ>  lmq.py の出力から候補を拾う
  python3 tools/dictionary.py metric <カテゴリ> <名前> <値> [<メモ>]  育ち具合を記録する
  python3 tools/dictionary.py status <カテゴリ>                    未確認の候補と記録の要約
  python3 tools/dictionary.py export <カテゴリ> <案件|-> <形式> <出力>  ブランドを各スキルの形で書き出す
      形式：brands-tsv（lm-search-kw-database の conf/brands.tsv）／brand-md（ブランド辞書_<カテゴリ>.md）
            ／research-conf（lm-research-kw-dictionary の conf.json の brands・exclude）

ブランドの正本はこのリポジトリ。カテゴリの dict.json の brands（競合・他社）と makers、案件の projects/<案件>/brand.json（自社）。
  brands の各ブランド：words（数える語）・names（名前・表記ゆれ）・rival_type（直接競合／量販。任意）・type（ブランド／商品／社名。任意）・note
  dict.json：brand_false_matches（比較ブランドと部分一致するが別ブランドの語）・not_brands（ブランドではないと判定した語）
  brand.json：own_entries（自社の表示名ごとの行。kind＝自社／自社他商品、name、type、names、note）

種類（候補の kind）：unmatched（辞書に当てはまらなかった語）／brand（辞書にないブランド）／theme（新しい話題・分類）
  ／exclude（別ジャンルの語）／label（グラフの項目名）／other
"""
import json, sys, os, glob, re, datetime

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today().isoformat()


def cat_dir(c):
    d = f'{R}/categories/{c}'
    if not os.path.isdir(d):
        sys.exit(f'カテゴリ {c} がない。python3 tools/dictionary.py find <語> で探すか、new で作る。')
    return d


def jload(p, default):
    return json.load(open(p)) if os.path.exists(p) else default


def jsave(p, x):
    json.dump(x, open(p, 'w'), ensure_ascii=False, indent=1)
    open(p, 'a').write('\n')


def _n(s):
    return s.replace(' ', '').replace('　', '').lower()


def _csv(name):
    import csv
    ps = sorted(glob.glob(f'{R}/reference/mybest/*/{name}'))
    return list(csv.DictReader(open(ps[-1], encoding='utf-8-sig'))) if ps else []


def find(word):
    """1. 辞書のあるカテゴリ → 2. 体系の中の場所（同じ大カテゴリの辞書）→ 3. マイベストの早見表（品目・ブランド・検索軸）"""
    w = _n(word); found = False
    tax = jload(f'{R}/common/taxonomy.json', {}).get('placement', {})
    print('■ 辞書のあるカテゴリ')
    for p in sorted(glob.glob(f'{R}/categories/*/dict.json')):
        d = json.load(open(p)); c = p.split('/')[-2]
        keys = [d.get('category', '')] + d.get('seeds', []) + list(d.get('brands', {})) + [n for b in d.get('brands', {}).values() for n in b.get('names', [])]
        hit = [k for k in keys if k and (_n(k) in w or w in _n(k))]
        if hit:
            found = True
            print(f'  {c}\t{d.get("category")}\t体系: {" > ".join(tax.get(c, []))}\t一致: {"、".join(sorted(set(hit))[:5])}')
    if not found:
        print('  なし')
    items = [x for x in _csv('03_品目.csv') if _n(x['名称']) in w or w in _n(x['名称'])]
    names = {_n(x['代表名称']): x for x in _csv('05_ブランド.csv') + _csv('04_企業.csv')}
    bhit = [v['代表名称'] for k, v in names.items() if len(k) > 1 and (k in w or w in k)]
    print('■ マイベストの早見表（未検証。辞書に入れる前にLMとLPで確かめる）')
    if not items and not bhit:
        print('  なし'); return
    if bhit:
        print(f'  ブランド・企業に一致: {"、".join(sorted(set(bhit))[:8])}')
    bigs = sorted({x['大カテゴリ'] for x in items})
    for b in bigs:
        near = [c for c, t in tax.items() if t and t[0] == b]
        print(f'  大カテゴリ: {b}\t同じ大カテゴリの辞書: {"、".join(near) or "なし"}')
    ax = {a['小分類ID']: f"{a['大分類']}／{a['小分類']}" for a in _csv('08_検索軸辞書.csv')}
    ab = {a['大分類ID']: a['大分類'] for a in _csv('08_検索軸辞書.csv')}
    prods = _csv('07_商品.csv'); conds = _csv('10_品目条件根拠.csv')
    for x in items[:8]:
        ps = [p for p in prods if p['品目ID'] == x['新候補ID']]
        brands = sorted({(p['ブランド候補'] or p['企業正規化']) for p in ps if (p['ブランド候補'] or p['企業正規化'])})
        cs = [c for c in conds if c['品目ID'] == x['新候補ID']]
        import collections
        top = collections.Counter(ax.get(c['小分類ID']) or ab.get(c['大分類ID'], '') for c in cs).most_common(5)
        print(f'  品目: {x["名称"]}（{x["状態"]}）商品{len(ps)}件')
        if brands:
            print(f'    ブランド・企業: {"、".join(brands[:15])}')
        if top:
            print(f'    よく出る検索軸: {"、".join(f"{k}({v})" for k, v in top if k)}')


def new(c, name):
    d = f'{R}/categories/{c}'
    if os.path.exists(d):
        sys.exit(f'{c} はすでにある')
    os.makedirs(d + '/data'); os.makedirs(d + '/reviews')
    jsave(d + '/dict.json', {"category": name, "version": f"{TODAY} 案（人の確認前）", "seeds": [], "exclude": [], "brands": {},
                             "product_names": [], "anxiety": {}, "combo_terms": [], "after": [], "product_search": [],
                             "makers": [], "category_terms": [], "keep_terms": [], "page": {}})
    jsave(d + '/candidates.json', {"items": []})
    jsave(d + '/metrics.json', {"runs": []})
    print(d)


def compose(c, proj=None):
    """カテゴリの定義＋案件の自社ブランド＋最新の検索数 → work/ に lmq.py 用の辞書を作る"""
    C = cat_dir(c); d = json.load(open(C + '/dict.json'))
    name = proj or c
    if proj:
        b = json.load(open(f'{R}/projects/{proj}/brand.json'))
        ob = d['brands'].setdefault(b['own_brand'], {"words": [], "names": [b['own_brand']]}); ob['own'] = True
        if b.get('url'): ob['url'] = b['url']
        for k, v in b.items():
            if k not in ('own_brand', 'url', 'own', 'category'): d[k] = v
    caches = sorted(glob.glob(C + '/data/cache_*.json'))
    if caches: d['cache'] = json.load(open(caches[-1]))
    W = f'{R}/work/{name}'; os.makedirs(W, exist_ok=True)
    jsave(W + '/dict.json', d)
    for f in glob.glob(C + '/data/*.json'):
        os.system(f'cp "{f}" "{W}/"')
    open(W + '/empty.json', 'w').write('[]')
    os.system(f'cp "{R}/tools/lmq.py" "{W}/"')
    print(W + '/dict.json')
    return W


def add(c, kind, text, source):
    C = cat_dir(c); p = C + '/candidates.json'; x = jload(p, {"items": []})
    if any(i['text'] == text and i.get('kind') == kind for i in x['items']):
        return False
    x['items'].append({"kind": kind, "text": text, "source": source, "found": TODAY, "status": "未確認"})
    jsave(p, x)
    return True


def from_lmq(c, md_path, source):
    """lmq.py の出力から、辞書に当てはまらなかった語・未登録ブランドの候補を拾う"""
    t = open(md_path).read(); n = 0
    for m in re.finditer(r'辞書に当てはまらなかった語：[^（]*（多い順に ([^）]+)）', t):
        for w in m.group(1).split('、'):
            n += add(c, 'unmatched', w.strip(), source)
    for m in re.finditer(r'競合の候補[^：]*：([^。\n]+)', t):
        for w in m.group(1).split('、'):
            n += add(c, 'brand', w.strip(), source)
    print(f'{n}件の候補を足した')


def metric(c, name, value, memo=''):
    C = cat_dir(c); p = C + '/metrics.json'; x = jload(p, {"runs": []})
    x['runs'].append({"date": TODAY, "name": name, "value": value, "memo": memo})
    jsave(p, x)


def status(c):
    C = cat_dir(c); d = json.load(open(C + '/dict.json'))
    items = jload(C + '/candidates.json', {"items": []})['items']
    open_ = [i for i in items if i.get('status') == '未確認']
    print(f'{d.get("category")}｜{d.get("version")}')
    print(f'未確認の候補 {len(open_)}件：' + '、'.join(f'{i["text"]}（{i.get("kind")}）' for i in open_[:15]))
    runs = jload(C + '/metrics.json', {"runs": []})['runs']
    for r in runs[-5:]:
        print(f'  {r["date"]} {r["name"]}={r["value"]} {r.get("memo", "")}')


def _brand_rows(c, proj):
    """正本から、区分（自社／自社他商品／競合／他社）・名称・種類・表記ゆれ・競合の種別・備考 の行を作る"""
    d = json.load(open(cat_dir(c) + '/dict.json')); rows = []; own_names = set()
    if proj:
        b = json.load(open(f'{R}/projects/{proj}/brand.json'))
        ents = b.get('own_entries') or [{"kind": "自社", "name": b['own_brand'], "type": "ブランド", "names": d['brands'].get(b['own_brand'], {}).get('names', [b['own_brand']])}]
        for e in ents:
            rows.append(dict(区分=e['kind'], 名称=e['name'], 種類=e.get('type', ''), 表記ゆれ=e.get('names', []), 競合の種別='', 備考=e.get('note', '')))
            own_names |= {_n(x) for x in [e['name']] + e.get('names', [])}
        own_names.add(_n(b['own_brand']))
    for k, v in d.get('brands', {}).items():
        if _n(k) in own_names or any(_n(x) in own_names for x in v.get('names', [])):
            continue
        rows.append(dict(区分='競合' if v.get('rival_type') else '他社', 名称=k, 種類=v.get('type', 'ブランド'), 表記ゆれ=v.get('names', []),
                         競合の種別=v.get('rival_type', ''), 備考=v.get('note', '')))
    for m in d.get('makers', []):
        rows.append(dict(区分='他社', 名称=m, 種類='社名', 表記ゆれ=[m], 競合の種別='', 備考='makers'))
    return d, rows


def export(c, proj, fmt, out):
    proj = None if proj in ('-', '') else proj
    d, rows = _brand_rows(c, proj)
    if fmt == 'brands-tsv':
        import csv
        with open(out, 'w', encoding='utf-8', newline='') as f:
            w = csv.writer(f, delimiter='\t'); w.writerow(['区分', '名称', '種類', '表記ゆれ', '競合の種別', '備考'])
            for r in rows:
                if r['区分'] == '他社': continue
                w.writerow([r['区分'], r['名称'], r['種類'], '／'.join(r['表記ゆれ']), r['競合の種別'], r['備考']])
    elif fmt == 'brand-md':
        L = '\n'.join; lab = iter('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
        cmp_ = [r for r in rows if r['区分'] in ('自社', '競合') and (r['区分'] == '自社' or r['競合の種別'] == '直接競合')]
        oth = [r for r in rows if r not in cmp_ and r['区分'] != '自社他商品']
        md = [f"# ブランド辞書：{d.get('category', c)}", '', f"- カテゴリKW：{d.get('category', c)}", '- 国：jp', f'- 作成日：{TODAY}',
              f"- 元データ：dictionary-jp（categories/{c}/dict.json" + (f"・projects/{proj}/brand.json" if proj else '') + '）から書き出し',
              '- 照合ルール：スペースの有無・大文字小文字を無視した部分一致。表記（別名）はカンマ区切り', '', '## 比較ブランド', '',
              '| ラベル | 表示名 | 表記（別名） |', '|---|---|---|']
        md += [f"| {next(lab)} | {r['名称']}{'（自社）' if r['区分'] == '自社' else ''} | {', '.join(r['表記ゆれ'])} |" for r in cmp_]
        md += ['', '## 他社', '', '| 名前 | 表記（別名） | 候補として出た語数 |', '|---|---|---|']
        md += [f"| {r['名称']} | {', '.join(r['表記ゆれ'])} | |" for r in oth]
        md += ['', '## 除外（比較ブランドと部分一致するが別ブランド）', ''] + [f"- {x['word'] if isinstance(x, dict) else x}" for x in d.get('brand_false_matches', [])]
        md += ['', '## ブランドではない語（判定済みの候補）', ''] + [f'- {x}' for x in d.get('not_brands', [])]
        md += ['', '## メモ', '', '- dictionary-jp から書き出したもの。直すときはこのmdではなく dictionary-jp の候補（candidates.json）に足す']
        open(out, 'w').write(L(md) + '\n')
    elif fmt == 'research-conf':
        x = jload(out, {})
        x['brands'] = {r['名称']: list(dict.fromkeys([r['名称']] + r['表記ゆれ'])) for r in rows if r['区分'] in ('自社', '競合')}
        x['exclude'] = [y['word'] if isinstance(y, dict) else y for y in d.get('brand_false_matches', [])]
        jsave(out, x)
    else:
        sys.exit('形式は brands-tsv／brand-md／research-conf')
    print(out, len(rows), '行')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    {'find': lambda: find(a[1]), 'new': lambda: new(a[1], a[2]), 'compose': lambda: compose(a[1], a[2] if len(a) > 2 else None),
     'add': lambda: print('足した' if add(a[1], a[2], a[3], a[4]) else 'すでにある'), 'from-lmq': lambda: from_lmq(a[1], a[2], a[3]),
     'metric': lambda: metric(a[1], a[2], a[3], a[4] if len(a) > 4 else ''), 'status': lambda: status(a[1]), 'export': lambda: export(a[1], a[2], a[3], a[4])}[a[0]]()
