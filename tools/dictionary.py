#!/usr/bin/env python3
"""カテゴリ辞書の道具。リポジトリの直下で使う。

  python3 tools/dictionary.py find <語>                          語に合うカテゴリを探す（辞書→体系の場所→マイベストの早見表）
  python3 tools/dictionary.py new <カテゴリ> <カテゴリ名>          新しいカテゴリの雛形を作る
  python3 tools/dictionary.py compose <カテゴリ> [<案件>]          lmq.py 用の辞書を work/ に組み立て、パスを出す
  python3 tools/dictionary.py add <カテゴリ> <種類> <内容> <出どころ>  候補を1件足す（同じ内容は足さない）
  python3 tools/dictionary.py from-lmq <カテゴリ> <lmqの出力.md> <出どころ>  lmq.py の出力から候補を拾う
  python3 tools/dictionary.py metric <カテゴリ> <名前> <値> [<メモ>]  育ち具合を記録する
  python3 tools/dictionary.py status <カテゴリ>                    未確認の候補と記録の要約
  python3 tools/dictionary.py from-kwdb <カテゴリ> <p1/conf か 基本DB.xlsx> <出どころ> [<案件>]  案件で確定したプロセス1の設定を辞書に取り込む（自社のルール・シードは案件へ）
  python3 tools/dictionary.py from-kwdb-data <カテゴリ> <p1/st か 基本DB.xlsx> <案件>  案件のプロセス1の取得データ（コピー・取り直しを含む）を data/ に取り込む
  python3 tools/dictionary.py from-p2 <カテゴリ> <ペルソナCEP.xlsx> <出どころ> [<p1/link.tsv>]  案件で確定したプロセス2の定義（CEP・条件の区分・購買セグメント・タイプ。数値なし）と、つながりの判定を辞書の p2_defs・kw_tags に取り込む
  python3 tools/dictionary.py ids                                 ブランドにIDを付ける（カテゴリ b001…・案件の自社 own01…）
  python3 tools/dictionary.py brand <カテゴリ|案件>/<ID>            キーでブランドを呼び出す（案件なら brand_terms も出す）
  python3 tools/dictionary.py export <カテゴリ> <案件|-> <形式> <出力>  ブランドを各スキルの形で書き出す
      形式：brands-tsv（lm-search-kw-database の conf/brands.tsv）／brand-md（ブランド辞書_<カテゴリ>.md）
            ／tags-tsv・rules-tsv・seeds-tsv（lm-search-kw-database の conf/tags.tsv・rules.tsv・seeds.tsv の初版）
            ／research-conf（lm-research-kw-dictionary の conf.json の brands・exclude）

ブランドの正本はこのリポジトリ。カテゴリの dict.json の brands（競合・他社）と makers、案件の projects/<案件>/brand.json（自社）。
  brands の各ブランド：words（数える語）・names（名前・表記ゆれ）・rival_type（直接競合／量販。任意）・type（ブランド／商品／社名。任意）・note
  dict.json：brand_false_matches（比較ブランドと部分一致するが別ブランドの語）・not_brands（ブランドではないと判定した語）
  brand.json：own_entries（自社の表示名ごとの行。id＝own01…、kind＝自社／自社他商品、name、type、names、note、
              category_brand_id＝カテゴリの brands にも同じブランドがあればそのID）
              brand_terms（自社ブランドとだけ一緒に検索される語。own_entries の id ごとに、区分→分類→語。tools/context.py が書く）
  brands の各ブランドには id（b001…）を付ける。キーは <カテゴリ>/<id>・<案件>/<id>

種類（候補の kind）：unmatched（辞書に当てはまらなかった語）／brand（辞書にないブランド）／theme（新しい話題・分類）
  ／exclude（別ジャンルの語）／label（グラフの項目名）／other
"""
import json, sys, os, glob, re, datetime, collections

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
            if k not in ('own_brand', 'url', 'own', 'category', 'brand_terms'): d[k] = v
        # 自社ブランドとだけ一緒に出る語（brand_terms）を、案件の辞書ではカテゴリの分類に足し戻す（lmq.py は自社名を含む語に不安の分類を当てるため）
        for terms in b.get('brand_terms', {}).values():
            for sec, gs in terms.items():
                for g, ws in gs.items():
                    if isinstance(d.get(sec), dict):
                        lst = d[sec].setdefault(g, [])
                    else:
                        lst = d.setdefault(sec, [])
                    lst += [w for w in ws if w not in lst]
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


def ids():
    """ブランドにIDを付ける（すでにあるIDは変えない）。カテゴリの brands は b001…、案件の own_entries は own01…。
    案件の自社ブランドがカテゴリの brands にもあれば category_brand_id で結ぶ。"""
    n_cat = n_own = 0
    for p in sorted(glob.glob(f'{R}/categories/*/dict.json')):
        d = json.load(open(p)); bs = d.get('brands') or {}
        used = {v.get('id') for v in bs.values() if isinstance(v, dict)}
        k = 0; ch = False
        for name, v in bs.items():
            if not isinstance(v, dict) or v.get('id'):
                continue
            while f'b{k + 1:03d}' in used: k += 1
            k += 1; v['id'] = f'b{k:03d}'; used.add(v['id']); ch = True; n_cat += 1
        if ch: jsave(p, d)
    for p in sorted(glob.glob(f'{R}/projects/*/brand.json')):
        b = json.load(open(p)); ch = False
        if not b.get('own_entries'):
            b['own_entries'] = [{"kind": "自社", "name": b['own_brand'], "type": "ブランド", "names": [b['own_brand']]}]; ch = True
        cat = jload(f'{R}/categories/{b.get("category")}/dict.json', {}).get('brands', {})
        used = {e.get('id') for e in b['own_entries']}; k = 0
        for e in b['own_entries']:
            if not e.get('id'):
                while f'own{k + 1:02d}' in used: k += 1
                k += 1; e['id'] = f'own{k:02d}'; used.add(e['id']); ch = True; n_own += 1
            if not e.get('category_brand_id'):
                ns = {_n(x) for x in [e['name']] + e.get('names', [])}
                hit = [v.get('id') for kk, v in cat.items() if isinstance(v, dict) and ({_n(kk)} | {_n(x) for x in v.get('names', [])}) & ns]
                if hit: e['category_brand_id'] = hit[0]; ch = True
        if ch: jsave(p, b)
    print(f'カテゴリのブランド {n_cat}件・案件の自社ブランド {n_own}件にIDを付けた')


def brand(key):
    """キーでブランドを呼び出す。<カテゴリ>/<ID>（例 iron-supplement/b003）か <案件>/<ID>（例 lepeel-mamatetsu/own02）"""
    a, i = key.split('/', 1)
    if os.path.isdir(f'{R}/projects/{a}'):
        b = json.load(open(f'{R}/projects/{a}/brand.json'))
        e = next((x for x in b.get('own_entries', []) if x.get('id') == i), None)
        if not e: sys.exit(f'{key} がない')
        out = dict(key=key, category=b.get('category'), entry=e, brand_terms=b.get('brand_terms', {}).get(i, {}))
        if e.get('category_brand_id'):
            out['category_key'] = f"{b.get('category')}/{e['category_brand_id']}"
    else:
        d = json.load(open(cat_dir(a) + '/dict.json'))
        hit = [(k, v) for k, v in d.get('brands', {}).items() if isinstance(v, dict) and v.get('id') == i]
        if not hit: sys.exit(f'{key} がない')
        k, v = hit[0]
        own = [f"{p.split('/')[-2]}/{e['id']}" for p in glob.glob(f'{R}/projects/*/brand.json')
               for e in json.load(open(p)).get('own_entries', []) if json.load(open(p)).get('category') == a and e.get('category_brand_id') == i]
        out = dict(key=key, name=k, entry=v, own_in_projects=own)
    print(json.dumps(out, ensure_ascii=False, indent=1))


def _kw_conf(src):
    """案件のプロセス1の設定を読む。src は p1/conf フォルダか、基本DBのExcel（KW分類表・対象外ルール・シードKW のシート）"""
    import pandas as pd
    if os.path.isdir(src):
        rd = lambda f: pd.read_csv(os.path.join(src, f), sep='\t', dtype=str, keep_default_na=False) if os.path.exists(os.path.join(src, f)) else pd.DataFrame()
        return rd('tags.tsv'), rd('rules.tsv'), rd('seeds.tsv')
    x = pd.ExcelFile(src)
    rd = lambda s: x.parse(s, dtype=str).fillna('') if s in x.sheet_names else pd.DataFrame()
    r = rd('対象外ルール').rename(columns={'例外（外さない語）': '例外'})
    return rd('KW分類表'), r, rd('シードKW')


def _terms(s):
    """「／」で区切る。かっこの中の「／」は区切らない（lm_kit の kwdb.py と同じ。例：フェリチン.*(低い／不足)）"""
    out, cur, depth = [], '', 0
    for ch in str(s or ''):
        if ch in '(（': depth += 1
        if ch in ')）': depth -= 1
        if ch == '／' and depth == 0:
            out.append(cur); cur = ''
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out if x.strip()]


def from_kwdb(c, src, source, proj=None):
    """案件で確定したプロセス1の設定（①-bのタグ・⑤の対象外ルール・カテゴリのシードKW）を辞書の kw_tags・kw_rules・kw_seeds に取り込む。
    同じ区分・タグ（ルール）は判定語を足し合わせる。自社に関わるもの（自社の他商品のルール・自社と競合のシード）は取り込まない。
    「要確認→対象外／有効」は案件の判断なので「要確認」に戻して持つ（次の案件で決め直す）。
    proj（dictionary-jp の案件名）を渡すと、自社に関わるルール・自社のシードは projects/<案件>/brand.json の kw_rules・kw_seeds に置く。"""
    C = cat_dir(c); p = C + '/dict.json'; d = json.load(open(p))
    tags, rules, seeds = _kw_conf(src)
    own = set()
    for b in glob.glob(f'{R}/projects/*/brand.json'):
        bj = json.load(open(b))
        if bj.get('category') == c:
            own |= {_n(x) for e in bj.get('own_entries', []) for x in [e['name']] + e.get('names', []) if len(_n(x)) >= 2}
    def no_own(ws): return [w for w in ws if not any(o in _n(w) for o in own)]
    def merge(lst, keyf, row, cols):
        k = keyf(row); hit = next((x for x in lst if keyf(x) == k), None)
        if hit is None:
            lst.append(row); return 1
        for col in cols:
            hit[col] = '／'.join(dict.fromkeys(_terms(hit.get(col, '')) + _terms(row.get(col, ''))))
        hit['出どころ'] = '、'.join(dict.fromkeys(hit.get('出どころ', '').split('、') + [source]))
        return 0
    n = collections.Counter()
    kt = d.setdefault('kw_tags', [])
    for _, r in tags.iterrows():
        if str(r.get('追加した段階', '')) == '既定' or not r.get('タグ'):
            continue
        ws = no_own(_terms(r['判定語']))
        if not ws: continue
        n['tags'] += merge(kt, lambda x: (x['区分'], x['タグ']), dict(区分=r['区分'], タグ=r['タグ'], 判定語='／'.join(ws), 例外=r.get('例外', ''),
                                                                        除いて照合=r.get('除いて照合', ''), 出どころ=source), ['判定語', '例外', '除いて照合'])
    kr = d.setdefault('kw_rules', [])
    pj = json.load(open(f'{R}/projects/{proj}/brand.json')) if proj else None
    for _, r in rules.iterrows():
        if '自社' in r['ルール']:
            if pj is not None:
                ws = _terms(r['判定語'])
                n['own_rules'] += merge(pj.setdefault('kw_rules', []), lambda x: x['ルール'],
                                        dict(判定=r['判定'], ルール=r['ルール'], 判定語='／'.join(ws), かつ=r.get('かつ', ''), 例外=r.get('例外', ''), 出どころ=source),
                                        ['判定語', 'かつ', '例外'])
            continue
        # 説明文が判定語に入っている古い行（「〜など」「目視で判定」「〇〇の判定語＋…」）は判定語として働かないので取り込まない
        ws = [w for w in no_own(_terms(r['判定語'])) if not re.search(r'など|目視|判定語', w)]
        if not ws: continue
        j = '要確認' if r['判定'].startswith('要確認') or '今回' in r['ルール'] else r['判定']   # 「今回は除外」はその案件の判断なので決め直す
        n['rules'] += merge(kr, lambda x: x['ルール'], dict(判定=j, ルール=r['ルール'], 判定語='／'.join(ws), かつ=r.get('かつ', ''),
                                                           例外=r.get('例外', ''), 出どころ=source), ['判定語', 'かつ', '例外'])
    ks = d.setdefault('kw_seeds', [])
    for _, r in seeds.iterrows():
        if pj is not None and r['区分'] == '自社' and r['KW'] and not any(_n(x['KW']) == _n(r['KW']) for x in pj.setdefault('kw_seeds', [])):
            pj['kw_seeds'].append(dict(軸=r.get('軸', ''), KW=r['KW'], 必須KW=r.get('必須KW', ''), 経路の起点=r.get('経路の起点', ''), 出どころ=source)); n['own_seeds'] += 1
        if r['区分'] not in ('カテゴリ', '競合') or not r['KW'] or any(o in _n(r['KW']) for o in own):
            continue
        if any(_n(x['KW']) == _n(r['KW']) for x in ks):
            continue
        ks.append(dict(区分=r['区分'], 軸=r.get('軸', ''), KW=r['KW'], 経路の起点=r.get('経路の起点', ''), 出どころ=source)); n['seeds'] += 1
    # カテゴリ名の決まり（category_rx）がなければ、案件の case.tsv の商品語・カテゴリ語から作る（語の出どころの判定に使う）
    if not d.get('category_rx') and os.path.isdir(src) and os.path.exists(os.path.join(src, 'case.tsv')):
        import pandas as pd
        cs = pd.read_csv(os.path.join(src, 'case.tsv'), sep='\t', dtype=str, keep_default_na=False)
        cv = dict(zip(cs['項目'], cs['内容']))
        ts = [w for w in _terms(cv.get('商品語', '')) + _terms(cv.get('カテゴリ語', '')) if len(_n(w)) >= 2]
        if ts:
            d['category_rx'] = '|'.join(re.escape(w) for w in sorted({_n(w) for w in ts}, key=lambda w: (-len(w), w)))
            d['category_rx_source'] = f'{TODAY} {source} の case.tsv（商品語・カテゴリ語）から自動で作った。直してよい'
            print('category_rx を作った：' + d['category_rx'])
    jsave(p, d)
    if pj is not None:
        jsave(f'{R}/projects/{proj}/brand.json', pj)
    print(f'取り込んだ（新しい行）：タグ{n["tags"]}・ルール{n["rules"]}・シード{n["seeds"]}・案件の自社ルール{n["own_rules"]}・自社シード{n["own_seeds"]}。'
          f'いま kw_tags {len(kt)}・kw_rules {len(kr)}・kw_seeds {len(ks)}')


def _kwdb_excel(xlsx):
    """基本DBのExcelから、keyword_info と同じ形の記録（48か月以上の月別があるもの）・intent の語・経路を作る"""
    import pandas as pd
    x = pd.ExcelFile(xlsx)
    k = x.parse('KW_RAW')
    mc = [col for col in k.columns if str(col).startswith('検索数_')]
    kw, short = {}, 0
    for _, r in k.iterrows():
        mv = [{"month": col[4:], "total": int(r[col])} for col in mc if pd.notna(r[col])]
        if len(mv) < 48:
            short += 1; continue
        a = {}
        if '検索数（直近3ヶ月平均）' in k.columns and pd.notna(r['検索数（直近3ヶ月平均）']): a['volume_avg'] = int(r['検索数（直近3ヶ月平均）'])
        if '年間検索数' in k.columns and pd.notna(r['年間検索数']): a['volume_total'] = int(r['年間検索数'])
        kw[_n(r['KW'])] = {"keyword": str(r['KW']), "ads_metrics": a, "monthly_volume": mv[-48:], "source": "基本DB（KW_RAW）"}
    intent = []
    if '全KW一覧' in x.sheet_names:
        a = x.parse('全KW一覧', dtype=str).fillna('')
        intent = list(a.loc[a['取得元'].str.startswith('intent'), 'KW'])
    paths = []
    if '経路_RAW' in x.sheet_names:
        p = x.parse('経路_RAW', dtype=str)
        sc = [col for col in p.columns if str(col).startswith('ステップ')]
        paths = [[w for w in r[sc] if isinstance(w, str) and w.strip()] for _, r in p.iterrows()]
        paths = [q for q in paths if q]
    return kw, intent, paths, short


def from_kwdb_data(c, st, proj):
    """案件のプロセス1の取得データ（p1/st/raw。前の案件からのコピー・取り直しを含む）を辞書の data/ に取り込む。
    keyword_info は48か月の月別があるものだけ（data/kwdb_<案件>_YYYY-MM.json）、intent の語と経路はそれぞれ別のファイル。
    辞書のデータにまだない検索語の数を metrics.json に残す（2026-12-04 利用者が決定：新しいものは辞書にも返す）"""
    import pandas as pd
    C = cat_dir(c); D = C + '/data'; os.makedirs(D, exist_ok=True)
    have = set()
    for p in glob.glob(D + '/*.json'):
        x = json.load(open(p)); rec = x.get('records') if isinstance(x, dict) else x
        if not isinstance(rec, list): continue
        for r in rec:
            if isinstance(r, dict) and 'keyword' in r: have.add(_n(r['keyword']))
            elif isinstance(r, str): have.add(_n(r))
            elif isinstance(r, list): have |= {_n(w) for w in r if isinstance(w, str)}
    kw, intent, paths, short = {}, [], [], 0
    if str(st).endswith('.xlsx'):   # 古い形式の案件（p1/st がなく基本DBのExcelだけ）：KW_RAW・経路_RAW・全KW一覧から読む
        kw, intent, paths, short = _kwdb_excel(st)
        m = pd.DataFrame(columns=['種類', 'ファイル'])
    else:
        raw = os.path.join(st, 'raw')
        m = pd.read_csv(os.path.join(raw, 'manifest.tsv'), sep='\t', dtype=str, keep_default_na=False)
    for _, r in m.iterrows():
        d = json.load(open(os.path.join(raw, r['ファイル']), encoding='utf-8'))
        if r['種類'] == 'kwinfo':
            for x in d:
                if len(x.get('monthly_volume') or []) >= 48: kw[_n(x['keyword'])] = x   # 後のファイル（取り直し）を優先
                else: short += 1
        elif r['種類'] in ('intent', 'intent0'):
            intent += [w for w in d if isinstance(w, str)]
        elif r['種類'] == 'path':
            paths += [p for p in d if isinstance(p, list)]
    ym = TODAY[:7]
    intent = list(dict.fromkeys(intent))
    new_kw = [k for k in kw if k not in have]
    new_words = {_n(w) for w in intent} | {_n(w) for p in paths for w in p}
    new_words = {w for w in new_words | set(kw) if w not in have}
    def dump(fn, x):   # データは大きいので空白を詰めて書く
        json.dump(x, open(f'{D}/{fn}', 'w'), ensure_ascii=False, separators=(',', ':'))
    dump(f'kwdb_{proj}_{ym}.json', {"fetched": TODAY, "note": f"lm_kit kw_db の取得データ（{proj}）。48か月の月別がある keyword_info だけ", "records": list(kw.values())})
    dump(f'kwdb_intent_{proj}_{ym}.json', intent)
    dump(f'kwdb_path_{proj}_{ym}.json', paths)
    metric(c, 'プロセス1の取得データの取り込み', f'検索語{len(kw)}語（辞書に新しい語{len(new_kw)}）・intent {len(intent)}語・経路{len(paths)}本',
           f'{proj}。辞書のデータにまだなかった語 {len(new_words)}（検索数つき {len(new_kw)}）。48か月に満たず入れなかった keyword_info {short}件')
    print(f'取り込んだ：検索語{len(kw)}語（新しい{len(new_kw)}）・intent {len(intent)}・経路{len(paths)}。辞書のデータになかった語 {len(new_words)}。'
          f'このあと python3 tools/context.py apply {c} で語の出どころを付け直す')


def export_kw(c, proj, fmt, out):
    """プロセス1（lm-search-kw-database）の conf の初版を書き出す。tags-tsv／rules-tsv／seeds-tsv"""
    import csv
    d = json.load(open(cat_dir(c) + '/dict.json'))
    rows = []
    if fmt == 'tags-tsv':
        cols = ['区分', 'タグ', '判定語', '例外', '除いて照合', '追加した段階']
        for t in d.get('kw_tags', []):
            rows.append([t['区分'], t['タグ'], t['判定語'], t.get('例外', ''), t.get('除いて照合', ''), f"辞書（{t.get('出どころ', '')}）"])
    elif fmt == 'rules-tsv':
        cols = ['判定', 'ルール', '判定語', 'かつ', '例外', '追加した段階']
        if proj:
            b = json.load(open(f'{R}/projects/{proj}/brand.json'))
            if b.get('kw_rules'):   # 案件で確定した自社のルール
                for r in b['kw_rules']:
                    rows.append([r['判定'], r['ルール'], r['判定語'], r.get('かつ', ''), r.get('例外', ''), f"S1（辞書：{proj}・{r.get('出どころ', '')}）"])
            else:
                oth = [x for e in b.get('own_entries', []) if e.get('kind') == '自社他商品' for x in e.get('names') or [e['name']]]
                if oth: rows.append(['対象外', '自社の他商品', '／'.join(dict.fromkeys(oth)), '', '', 'S1（辞書：案件の自社他商品。表記を確かめる）'])
        for r in d.get('kw_rules', []):
            rows.append([r['判定'], r['ルール'], r['判定語'], r.get('かつ', ''), r.get('例外', ''), f"S1（辞書：{r.get('出どころ', '')}）"])
        have = {_n(w) for r in d.get('kw_rules', []) for w in _terms(r['判定語'])}
        ex = [w for w in d.get('exclude', []) if _n(w) not in have]
        if ex: rows.append(['要確認', '別ジャンル・ターゲット外の候補（カテゴリ辞書の exclude）', '／'.join(ex), '', '', 'S1（辞書：exclude）'])
    elif fmt == 'seeds-tsv':
        cols = ['区分', '軸', 'KW', '必須KW', '経路の起点', '備考']
        for s in d.get('kw_seeds', []):
            if s.get('区分', 'カテゴリ') == 'カテゴリ':
                rows.append(['カテゴリ', s.get('軸', ''), s['KW'], '', s.get('経路の起点', ''), f"辞書（{s.get('出どころ', '')}）"])
        if not d.get('kw_seeds'):
            for s in d.get('seeds', []):
                rows.append(['カテゴリ', '中心', s, '', '', '辞書（seeds）'])
        if proj:
            b = json.load(open(f'{R}/projects/{proj}/brand.json'))
            if b.get('kw_seeds'):   # 案件で確定した自社のシード
                for s in b['kw_seeds']:
                    rows.append(['自社', s.get('軸', ''), s['KW'], s.get('必須KW', ''), s.get('経路の起点', ''), f"辞書（{proj}・{s.get('出どころ', '')}）"])
            else:
                for e in b.get('own_entries', []):
                    if e.get('kind') == '自社':
                        rows.append(['自社', '', (e.get('names') or [e['name']])[0], '', '', f"辞書（{proj}/{e.get('id', '')}）"])
        comp_seeds = [s for s in d.get('kw_seeds', []) if s.get('区分') == '競合']   # 前の案件で確定した競合のシードを先に使う
        for s in comp_seeds:
            rows.append(['競合', s.get('軸', ''), s['KW'], '', s.get('経路の起点', ''), f"辞書（{s.get('出どころ', '')}）"])
        for k, v in d.get('brands', {}).items():
            if isinstance(v, dict) and v.get('rival_type') in ('直接競合', '量販'):
                if proj and any(_n(x) in {_n(y) for e in b.get('own_entries', []) for y in [e['name']] + e.get('names', [])} for x in [k] + v.get('names', [])):
                    continue
                ns = {_n(x) for x in [k] + v.get('names', []) + v.get('words', []) if len(_n(x)) >= 2}
                if any(any(x in _n(s['KW']) for x in ns) for s in comp_seeds):
                    continue   # 前の案件のシードにある競合
                rows.append(['競合', '', (v.get('words') or [k])[0], '', '', f"辞書（{c}/{v.get('id', '')}・{v['rival_type']}。新しい競合）"])
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'); w.writerow(cols); w.writerows(rows)
    print(out, len(rows), '行')


def export(c, proj, fmt, out):
    proj = None if proj in ('-', '') else proj
    if fmt in ('tags-tsv', 'rules-tsv', 'seeds-tsv'):
        return export_kw(c, proj, fmt, out)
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
        sys.exit('形式は brands-tsv／brand-md／research-conf／tags-tsv／rules-tsv／seeds-tsv')
    print(out, len(rows), '行')


def from_p2(c, xlsx, source, link=None):
    """案件で確定したプロセス2（lm_kit persona_cep）の定義を辞書の p2_defs に取り込む。数値（規模・割合）は入れない。
    cep：CEP・選び方・手段・価値の言葉・未接続（名前・種別・含むタグ）／conditions：条件の区分（必須寄り・優先寄り・不明と確度）／
    segments：購買セグメントと選び方のタイプ（名前・必須の条件・優先の条件）／personas：旧ペルソナ（ID・名前・タグと基準。参考。分ける単位は購買セグメント）。
    link（p1/link.tsv、lm_kit kw_db/link.py）を渡すと、kw_tags の各タグに つながり（出どころ→区分）を付ける。
    同じ出どころの行は入れ替える（やり直してよい）。"""
    import pandas as pd
    C = cat_dir(c); p = C + '/dict.json'; d = json.load(open(p))
    x = pd.ExcelFile(xlsx); rd = lambda s: x.parse(s, dtype=str).fillna('') if s in x.sheet_names else pd.DataFrame()
    P = d.setdefault('p2_defs', {})
    for k in ('cep', 'conditions', 'segments', 'personas'):
        P[k] = [r for r in P.get(k, []) if r.get('出どころ') != source]
    n = collections.Counter()
    for sheet, kind in (('CEP', 'CEP'), ('選び方・手段の入口', None), ('価値の言葉・未接続', None)):
        for _, r in rd(sheet).iterrows():
            P['cep'].append(dict(種別=kind or r.get('種別', ''), 名前=r['名前'], 含むタグ=r.get('含むタグ', ''), 出どころ=source)); n['cep'] += 1
    for _, r in rd('条件の区分').iterrows():
        P['conditions'].append(dict(条件=r['条件'], 区分=r['区分'], 確度=r.get('確度', ''), 出どころ=source)); n['conditions'] += 1
    for sheet in ('購買セグメント一覧', '選び方のタイプ'):
        for _, r in rd(sheet).iterrows():
            P['segments'].append(dict(層=r['層'], 名前=r['名前'], 必須の条件=r.get('必須の条件', ''), 優先の条件=r.get('優先の条件', ''),
                                      下限未満=r.get('下限未満', ''), 出どころ=source)); n['segments'] += 1
    pd_ = rd('ペルソナ辞書')
    tags_of = {}
    for _, r in pd_.iterrows():
        if r.get('ペルソナ'): tags_of.setdefault(r['ペルソナ'], []).append(f"{r['タグ']}（{r.get('基準', '')}）")
    for _, r in rd('ペルソナ一覧').iterrows():
        P['personas'].append(dict(ID=r['ペルソナ'], 名前=r.get('名前', ''), タグと基準='／'.join(tags_of.get(r['ペルソナ'], [])), 出どころ=source)); n['personas'] += 1
    P['rule'] = 'lm-cases のプロセス2で確定した定義だけ（数値なし）。personas は旧ペルソナで参考（分ける単位は購買セグメント）。案件ごとに出どころを付け、案件をまたいで混ぜない。from-p2 で取り込む'
    if link:
        L = pd.read_csv(link, sep='\t', dtype=str).fillna('')
        k2 = {r['タグ']: r['区分'] for _, r in L.iterrows()}
        for t in d.get('kw_tags', []):
            if t['タグ'] in k2:
                t.setdefault('つながり', {})[source] = k2[t['タグ']]; n['link'] += 1
        miss = sorted(set(k2) - {t['タグ'] for t in d.get('kw_tags', [])})
        if miss: print('kw_tags にないタグ（先に from-kwdb で取り込む）：' + '・'.join(miss))
    jsave(p, d)
    print(f'取り込んだ：CEP・選び方{n["cep"]}・条件{n["conditions"]}・セグメントとタイプ{n["segments"]}・旧ペルソナ{n["personas"]}・つながり{n["link"]}（出どころ {source}）')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    {'find': lambda: find(a[1]), 'new': lambda: new(a[1], a[2]), 'compose': lambda: compose(a[1], a[2] if len(a) > 2 else None),
     'add': lambda: print('足した' if add(a[1], a[2], a[3], a[4]) else 'すでにある'), 'from-lmq': lambda: from_lmq(a[1], a[2], a[3]),
     'metric': lambda: metric(a[1], a[2], a[3], a[4] if len(a) > 4 else ''), 'status': lambda: status(a[1]), 'export': lambda: export(a[1], a[2], a[3], a[4]),
     'ids': lambda: ids(), 'brand': lambda: brand(a[1]), 'from-kwdb': lambda: from_kwdb(a[1], a[2], a[3], a[4] if len(a) > 4 else None),
     'from-kwdb-data': lambda: from_kwdb_data(a[1], a[2], a[3]),
     'from-p2': lambda: from_p2(a[1], a[2], a[3], a[4] if len(a) > 4 else None)}[a[0]]()
