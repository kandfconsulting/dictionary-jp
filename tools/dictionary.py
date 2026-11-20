#!/usr/bin/env python3
"""カテゴリ辞書の道具。リポジトリの直下で使う。

  python3 tools/dictionary.py find <語>                          語に合うカテゴリを探す（カテゴリ名・起点語・ブランド名）
  python3 tools/dictionary.py new <カテゴリ> <カテゴリ名>          新しいカテゴリの雛形を作る
  python3 tools/dictionary.py compose <カテゴリ> [<案件>]          lmq.py 用の辞書を work/ に組み立て、パスを出す
  python3 tools/dictionary.py add <カテゴリ> <種類> <内容> <出どころ>  候補を1件足す（同じ内容は足さない）
  python3 tools/dictionary.py from-lmq <カテゴリ> <lmqの出力.md> <出どころ>  lmq.py の出力から候補を拾う
  python3 tools/dictionary.py metric <カテゴリ> <名前> <値> [<メモ>]  育ち具合を記録する
  python3 tools/dictionary.py status <カテゴリ>                    未確認の候補と記録の要約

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


def find(word):
    w = word.replace(' ', '').lower()
    for p in sorted(glob.glob(f'{R}/categories/*/dict.json')):
        d = json.load(open(p)); c = p.split('/')[-2]
        keys = [d.get('category', '')] + d.get('seeds', []) + list(d.get('brands', {})) + [n for b in d.get('brands', {}).values() for n in b.get('names', [])]
        hit = [k for k in keys if k and (k.replace(' ', '').lower() in w or w in k.replace(' ', '').lower())]
        if hit:
            print(f'{c}\t{d.get("category")}\t一致: {"、".join(sorted(set(hit))[:5])}')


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


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    {'find': lambda: find(a[1]), 'new': lambda: new(a[1], a[2]), 'compose': lambda: compose(a[1], a[2] if len(a) > 2 else None),
     'add': lambda: print('足した' if add(a[1], a[2], a[3], a[4]) else 'すでにある'), 'from-lmq': lambda: from_lmq(a[1], a[2], a[3]),
     'metric': lambda: metric(a[1], a[2], a[3], a[4] if len(a) > 4 else ''), 'status': lambda: status(a[1])}[a[0]]()
