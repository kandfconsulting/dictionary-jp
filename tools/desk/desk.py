#!/usr/bin/env python3
"""LM調査デスク（調査ツールのページ）。リポジトリの直下で使う。

  python3 tools/desk/desk.py add <案件> <種類> <語> <取得データ.json> [<検索数.json>]
      LMから取ったデータを data/ に保存し、案件の結果一覧（projects/<案件>/desk.json）に足す。結果のidを出す。
      種類：cooccur（共起語：intent_finder＋keyword_info）／path（検索の流れ：path_finder）／aio（AIO：ai_overview）
  python3 tools/desk/desk.py build <案件>
      work/<案件>/desk/ に index.html（調査ツール）・results.html（結果を見るページ）・results/<id>.json を作る（Excelはページの中で作る）。
  python3 tools/desk/desk.py hyp <案件> <仮説の設定.json>
      仮説を取得済みのデータで判定し、結果に足す（設定：hypothesis, kind=growth|compare|na, name, brand（会社の語に絞る）, terms, exclude, expect, other, reason, limits）。
  python3 tools/desk/desk.py words <案件>
      調べる語の候補（カテゴリ・自社・競合）を出す。

取得データは categories/<カテゴリ>/data/ に置く（リポジトリの外に出さない）。ページは利用者だけが見る非公開のアーティファクトに載せる。
"""
import json, sys, os, re, hashlib, datetime, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dictionary
R = dictionary.R
HERE = os.path.dirname(os.path.abspath(__file__))
TODAY = datetime.date.today().isoformat()
KINDS = {
    'cooccur': {'name': '共起語', 'calls': 'intent_finder（関連語の上限まで）＋keyword_info all（上位300語：検索数・4年分の月次・検索意図・検索結果の表示）', 'lm': 2},
    'path': {'name': '検索の流れ', 'calls': 'path_finder（経路の上限1,000本）', 'lm': 1},
    'aio': {'name': 'AIO', 'calls': 'ai_overview（関連語のうち検索数の多い50語）', 'lm': 1},
    'hyp': {'name': '仮説', 'calls': '取得済みのデータ（足りないときだけ keyword_info 1回）', 'lm': 0},
}
# 仮説の判定の決まり
HYP_MIN_WORDS, HYP_MIN_VOL, HYP_UP, HYP_DOWN = 10, 1000, 10, -10
TITLES = {"q1": "関心は伸びているか、縮んでいるか", "q11": "この市場にどれくらい関心があるか", "q2": "前の年より伸びている話題は何か",
          "q6": "月ごとに、関心はどう変わるか", "q4": "自社の名前と一緒に、何が気にされているか（検討の段階）", "q14": "〇〇と一緒に調べられる言葉",
          "q7": "買う場所への関心", "q15": "自社の名前と一緒の、利用中の手続き・解約への関心", "q3": "競合と比べて、どれくらい注目されているか",
          "q12": "自社はどんなことと一緒に関心を持たれているか（手続きを含む全体）", "q21": "〇〇に関する悩みや不安は何か", "q20": "どんな目的の人が探しているか（ジョブ別のペルソナ）", "q19": "何がきっかけで、このカテゴリを探し始めるか", "q17": "自社と競合は、それぞれどんなことと一緒に関心を持たれているか", "q18": "ネットで自社と比べられている競合はどこか", "q16": "自社の名前を検索する直前に、何が調べられているか", "q22": "カテゴリの検索から、自社まで届いている割合", "q23": "カテゴリを調べたあと、最初に探されるブランドはどれか", "q24": "どの悩みの検索が、自社ではなく競合に届いているか", "q25": "どのきっかけが伸びているか", "q26": "優先して答えるべき悩みはどれか", "q28": "主要な語の検索結果で、自社のサイトは何位に出ているか", "q29": "検索結果の上位には、どんな種類のサイトが多いか", "q30": "検索結果の上位で、各社は何を伝えているか", "q31": "「他の人はこちらも質問」にどんな質問が出ているか", "q32": "自社の名前で調べた人には、何が見えているか", "q5": "GoogleのAIの答えに、自社は出てくるか",
          "q10": "AIは何を根拠に答えているか", "q13": "AIは自社と競合をどう紹介しているか"}
# 問いのメニュー。番号はメニューの並び順（Q1〜Q13）。依頼の文「Q<番号>」は、右の内部の問い（lmq.py の q〇）で答える。
MENU = [
    ['① 消費者は何に困り、何を求めているか（調べている言葉から）', [
        ['q19', '治療費の負担をきっかけに探し始める流れが最も多く、次いで病気や症状。'],
        ['q25', '治療費やお金の負担をきっかけにした関心が、前の年より伸びている。病気や症状は横ばい。'],
        ['q20', '最も大きいのは「入るべきか迷っている人」。次いで「高齢のペットに入れたい人」。'],
        ['q21', '最も大きいのは「入るべきか」。「請求のしやすさ」は小さいが、前の年より大きくなっている。'],
        ['q11', '「〇〇」そのものへの関心と、会社名から探す関心が、ほぼ同じ大きさで並ぶ。'],
        ['q1', '1年で見ると前の年より大きい。ただし直近の月は、前の年の同じ月を下回った。'],
        ['q2', '「〇〇 比較」と、ある会社への関心が最も伸びている。'],
        ['q6', '3〜4月と8月に高まり、6月は落ち着く。'],
        ['q4', '自社と一緒に最も気にされているのは料金。次いで口コミとデメリット。'],
        ['q7', '通販サイトで買うことへの関心が最も大きく、店で買うことはその半分ほど。']]],
    ['② 自社・競合はどう認識されているか（調べている言葉から）', [
        ['q3', '最も注目されているのはA社。自社は3番手で、前の年より注目が高まっている。'],
        ['q23', 'カテゴリを調べたあと最初に探されるのはA社が半分ほど。自社は最初に探される会社としては出てこない。'],
        ['q22', 'カテゴリの検索から最も届いているのはA社で、届く道も多い。自社に届く流れはわずか。'],
        ['q18', '自社と一緒に最も多く調べられている競合はA社で、自社を調べたあとにA社を調べる流れが多い。'],
        ['q17', 'A社は保険料、B社は補償の内容、自社は請求などの手続きと一緒の関心が大きい。'],
        ['q24', '評判や料金の悩みを調べた流れの半分ほどがA社などの競合に届き、自社に届く流れはない。'],
        ['q15', '利用中の手続きへの関心が大きく、解約への関心は小さい。'],
    ]],
    ['③ 消費者に何が見えているか（検索結果・AIの答えから）', [
        ['q28', '「〇〇」では自社は12位で、上位は比較サイトと他社の公式が並ぶ。「やめた理由」では自社の記事が1位。'],
        ['q29', '上位に最も多いのは他社の公式サイトで、次いで比較サイト。自社の公式は少ない。'],
        ['q32', '自社の名前で調べると自社のサイトが1位。続いて比較サイトの紹介ページが並び、「欠点」「評判」の質問が出る。'],
        ['q30', 'A社は「窓口精算」と「高齢でも入れる」、自社は「補償の中身」を伝えている。'],
        ['q31', '「入ってはいけない」「デメリット」など、入るかどうか迷う人向けの質問が多い。'],
        ['q5', '自社はAIの答えに出てくるが、A社の半分ほどにとどまる。'],
        ['q13', 'AIはA社を「窓口で精算できる」点で紹介し、自社は一覧の中の1社として出ることが多い。'],
        ['q10', 'AIの答えの根拠は、各社の公式サイトが最も多く、次いで比較サイト。']]],
]
NUM = {q: i for i, q in enumerate([q for _, qs in MENU for q, _ in qs], 1)}


def P(proj): return f'{R}/projects/{proj}'
def jl(p, d=None): return json.load(open(p)) if os.path.exists(p) else d
def js(p, x): json.dump(x, open(p, 'w'), ensure_ascii=False, indent=1)
def n(s): return re.sub(r'[\s　]', '', str(s)).lower()


def ctx(proj):
    brand = json.load(open(P(proj) + '/brand.json')); cfg = jl(P(proj) + '/config.json', {})
    d = json.load(open(f'{R}/categories/{brand["category"]}/dict.json'))
    own = brand['own_brand']
    names = {}
    for k, b in d.get('brands', {}).items():
        names[k] = sorted({k} | set(b.get('names', [])), key=len, reverse=True)
    names.setdefault(own, [own])
    names[own] = sorted(set(names[own]) | set(brand.get('own_products', {}).get('include', [])) | {own}, key=len, reverse=True)
    rivals = [k for k in d.get('brands', {}) if k != own]
    return dict(brand=brand, cfg=cfg, dict=d, own=own, rivals=rivals, names=names,
                category=d.get('category', ''), seed=(d.get('seeds') or [d.get('category', '')])[0])


def brand_of(word, C):
    w = n(word); hit = []
    for k, ns in C['names'].items():
        for x in ns:
            x = n(x)
            if len(x) >= 2 and x in w:
                hit.append(k); break
    return hit


def add(proj, kind, word, raw_path, extra_path=None):
    C = ctx(proj); cat = C['brand']['category']
    rid = 'r-' + TODAY.replace('-', '') + '-' + kind + '-' + hashlib.sha1((kind + word + str(datetime.datetime.now())).encode()).hexdigest()[:5]
    rec = {'kind': kind, 'word': word, 'fetched': TODAY, 'calls': KINDS[kind]['calls'], 'raw': json.load(open(raw_path))}
    if extra_path: rec['volumes'] = json.load(open(extra_path))
    fn = f'desk_{rid[2:]}_{TODAY[:7]}.json'
    js(f'{R}/categories/{cat}/data/{fn}', rec)
    dk = jl(P(proj) + '/desk.json', {'results': []})
    dk['results'].insert(0, {'id': rid, 'kind': kind, 'word': word, 'date': TODAY, 'data': f'categories/{cat}/data/{fn}'})
    js(P(proj) + '/desk.json', dk)
    print(rid)


def vol_map(C, rec):
    m = {}
    caches = sorted(f for f in os.listdir(f'{R}/categories/{C["brand"]["category"]}/data') if f.startswith('cache_'))
    if caches:
        for r in json.load(open(f'{R}/categories/{C["brand"]["category"]}/data/{caches[-1]}')).get('records', []):
            m[r['keyword']] = r.get('ads_metrics', {})
    for r in rec.get('volumes') or []:
        m[r['keyword']] = r.get('ads_metrics', {})
    return m


def t_cooccur(C, rec):
    vm = vol_map(C, rec); rows = []
    for i, w in enumerate(rec['raw'], 1):
        a = vm.get(w, {}); b = brand_of(w, C)
        rows.append([i, w, a.get('volume_avg', ''), a.get('volume_total', ''),
                     '' if a.get('volume_trend') is None else round(a['volume_trend'] * 100), a.get('cpc', ''), a.get('competition_index', ''),
                     '、'.join(b), '自社' if C['own'] in b else ('競合' if b else '')])
    head = ['順位', 'キーワード', '月間検索数（直近3ヶ月平均）', '年間検索数', '3ヶ月前比（%）', 'CPC（USD）', '広告の競合度', 'ブランド', '自社・競合']
    nv = sum(1 for r in rows if r[2] != '')
    cnt = collections.Counter(b for r in rows for b in r[7].split('、') if b)
    summ = [f'「{rec["word"]}」を含む関連語 {len(rows):,}語（検索数の多い順）。', f'検索数を付けたのは上位 {nv}語。それより下は順位だけ。']
    if cnt: summ.append('ブランドを含む語が多い順：' + '、'.join(f'{k}（{v}語）' for k, v in cnt.most_common(6)))
    side = {'title': 'ブランドを含む語の数', 'head': ['ブランド', '語の数', '自社・競合'],
            'rows': [[k, v, '自社' if k == C['own'] else '競合'] for k, v in cnt.most_common()]}
    return head, rows, summ, [side]


def t_path(C, rec):
    w = n(rec['word']); before = collections.Counter(); after = collections.Counter(); rows = []
    mx = max((len(p) for p in rec['raw']), default=0)
    for i, p in enumerate(rec['raw'], 1):
        idx = next((j for j, x in enumerate(p) if n(x) == w), None)
        if idx is not None:
            if idx > 0: before[p[idx - 1]] += 1
            if idx + 1 < len(p): after[p[idx + 1]] += 1
        rows.append([i] + p + [''] * (mx - len(p)) + [len(p)])
    head = ['番号'] + [f'{k + 1}つ目' for k in range(mx)] + ['語の数']
    starts = sum(1 for p in rec['raw'] if p and n(p[0]) == w)
    summ = [f'「{rec["word"]}」を通る検索の流れ {len(rows):,}本。', f'「{rec["word"]}」から始まる流れは {starts:,}本、前に別の語がある流れは {len(rows) - starts:,}本。']
    def tb(t, c): return {'title': t, 'head': ['キーワード', '本数', 'ブランド'], 'rows': [[k, v, '、'.join(brand_of(k, C))] for k, v in c.most_common(30)]}
    return head, rows, summ, [tb(f'「{rec["word"]}」の直前に調べられた語', before), tb(f'「{rec["word"]}」の直後に調べられた語', after)]


def aio_text(item):
    out = []
    for b in item.get('data', {}).get('text_blocks', []):
        if b.get('snippet'): out.append(b['snippet'])
        for li in b.get('list', []) or []:
            if li.get('snippet'): out.append('・' + li['snippet'])
    return '\n'.join(out)


def t_aio(C, rec):
    raw = rec['raw']; raw = raw.get('data', raw) if isinstance(raw, dict) else raw
    rows = []; dom = collections.Counter(); men = collections.Counter(); own_dom = C['brand'].get('url', '')
    for i, it in enumerate(raw, 1):
        txt = aio_text(it); b = brand_of(txt, C)
        for x in b: men[x] += 1
        ds = []
        for r in it.get('data', {}).get('references', []) or []:
            m = re.match(r'https?://([^/]+)', r.get('url', '') or '')
            if m:
                d = m.group(1).replace('www.', '')
                if d not in ds: ds.append(d)
        for d in ds: dom[d] += 1
        rows.append([i, it.get('keyword', ''), it.get('volume', ''), (it.get('collected_at') or '')[:10],
                     '出る' if C['own'] in b else '出ない', '、'.join(x for x in b if x != C['own']), '、'.join(ds[:8]),
                     '引用あり' if own_dom and any(own_dom.split('/')[0] in d for d in ds) else '', txt])
    head = ['番号', 'キーワード', '月間検索数', 'AIOの取得日', '自社の名前', '名前が出た競合', '引用元のサイト', '自社サイトの引用', 'AIOの本文']
    no = sum(1 for r in rows if r[4] == '出る')
    summ = [f'AIOが出た語 {len(rows)}語。', f'自社（{C["own"]}）の名前が出たのは {no}語。']
    if men: summ.append('名前が出た回数の多い順：' + '、'.join(f'{k}（{v}）' for k, v in men.most_common(6)))
    side = [{'title': '名前が出た語の数', 'head': ['ブランド', '語の数', '自社・競合'], 'rows': [[k, v, '自社' if k == C['own'] else '競合'] for k, v in men.most_common()]},
            {'title': '引用の多いサイト', 'head': ['サイト', '語の数', ''], 'rows': [[k, v, '自社' if own_dom and own_dom.split('/')[0] in k else ''] for k, v in dom.most_common(30)]}]
    return head, rows, summ, side



def _kwdata(C):
    """カテゴリの取得済みデータから、語の一覧と検索数（月次つき）を集める"""
    dd = f'{R}/categories/{C["brand"]["category"]}/data'; words = []; V = {}
    for f in sorted(os.listdir(dd)):
        try: x = json.load(open(f'{dd}/{f}'))
        except Exception: continue
        if isinstance(x, dict) and 'records' in x: x = x['records']
        if isinstance(x, list) and x and isinstance(x[0], str) and not f.startswith('path'): words += x
        elif isinstance(x, list) and x and isinstance(x[0], dict) and 'monthly_volume' in x[0]:
            for r in x: V[r['keyword']] = r
    return list(dict.fromkeys(words + list(V))), V


def _vol(x, back=0):
    mv = x.get('monthly_volume') or []
    seg = mv[-12 - back:len(mv) - back] if back else mv[-12:]
    return sum(m.get('total', 0) for m in seg) / 12 if len(seg) == 12 else None


def _group(C, words, V, terms, exclude=(), brand=None):
    nn = lambda w: re.sub(r'\s', '', w).lower()
    ts = [nn(t) for t in terms]; ex = [nn(t) for t in exclude]
    seen = set(); rows = []; a = b = 0; nb = 0
    for w in words:
        if w not in V: continue
        bw = brand_of(w, C)
        if (brand and brand not in bw) or (not brand and bw): continue   # brand を指定したときはその会社の語だけ、なければ会社名の語を除く
        w2 = nn(w)
        if (ts and not any(t in w2 for t in ts)) or any(e in w2 for e in ex): continue
        cur, prev = _vol(V[w]), _vol(V[w], 12)
        if cur is None: continue
        key = (round(cur), round(prev or 0))
        if key in seen: continue
        seen.add(key); a += cur
        if prev: b += prev; nb += 1
        rows.append([w, round(cur), round(prev) if prev else '', round((cur / prev - 1) * 100) if prev else ''])
    rows.sort(key=lambda r: -r[1])
    return {'n': len(rows), 'vol': a, 'prev': b, 'yoy': (a / b - 1) * 100 if b else None, 'rows': rows}


def hyp(proj, spec_path):
    """仮説を判定して結果に足す。spec：{hypothesis, kind: growth|compare|na, terms, exclude, expect: up|down, other:{name,terms,exclude}, reason}"""
    C = ctx(proj); sp = json.load(open(spec_path)); words, V = _kwdata(C)
    H = sp['hypothesis']; kind = sp.get('kind', 'growth'); out = {'hypothesis': H, 'spec': sp}
    if kind == 'na':
        verdict, sentence = '判定できない', sp.get('reason', '検索データでは確かめられない仮説。'); groups = []
    else:
        g = _group(C, words, V, sp['terms'], sp.get('exclude', []), sp.get('brand')); g['name'] = sp.get('name', '仮説の言葉'); groups = [g]
        if kind == 'compare':
            o = sp['other']; g2 = _group(C, words, V, o['terms'], o.get('exclude', []), o.get('brand')); g2['name'] = o['name']; groups.append(g2)
        short = [x for x in groups if x['n'] < HYP_MIN_WORDS or x['vol'] < HYP_MIN_VOL]
        if short:
            verdict = '判定できない'
            sentence = '根拠の言葉が足りない（' + '、'.join(f"{x['name']}：{x['n']}語・月{round(x['vol']):,}回" for x in short) + f'。{HYP_MIN_WORDS}語以上かつ月{HYP_MIN_VOL:,}回以上が必要）。'
        elif kind == 'growth':
            y = g['yoy']; up = sp.get('expect', 'up') == 'up'
            if y is None: verdict, sentence = '判定できない', '前の年の検索数がない。'
            else:
                state = '伸びている' if y >= HYP_UP else ('縮んでいる' if y <= HYP_DOWN else '横ばい')
                ok = (y >= HYP_UP) if up else (y <= HYP_DOWN)
                verdict = '裏付けあり' if ok else ('裏付けなし（横ばい）' if state == '横ばい' else '裏付けなし（逆）')
                sentence = f"関心は前の年より{state}（{y:+.1f}%）。"
        else:
            a, b = groups
            ok = a['vol'] > b['vol'] * 1.1; tie = abs(a['vol'] - b['vol']) <= b['vol'] * 0.1
            verdict = '裏付けあり' if ok else ('裏付けなし（同じくらい）' if tie else '裏付けなし（逆）')
            sentence = f"「{a['name']}」は「{b['name']}」の{a['vol'] / b['vol']:.1f}倍の関心。"
    out.update(verdict=verdict, sentence=sentence, groups=groups,
               limits=sp.get('limits', []) + ['関心の大きさは検索の回数で、人数ではない。', '検索数が分かる語だけを数えた（取得済みのデータの範囲）。'])
    rid = 'h-' + hashlib.sha1((H + TODAY).encode()).hexdigest()[:8]
    dk = jl(P(proj) + '/desk.json', {'results': []})
    dk['results'] = [r for r in dk['results'] if r['id'] != rid]
    fn = f'hyp_{rid[2:]}_{TODAY[:7]}.json'
    js(f'{R}/categories/{C["brand"]["category"]}/data/{fn}', out)
    dk['results'].insert(0, {'id': rid, 'kind': 'hyp', 'word': H, 'date': TODAY, 'data': f'categories/{C["brand"]["category"]}/data/{fn}'})
    js(P(proj) + '/desk.json', dk)
    print(rid, verdict, sentence)


def t_hyp(C, rec):
    head = ['語', '月の回数（直近12ヶ月平均）', '前の年', '前年比（%）', 'まとまり']
    rows = [r + [g['name']] for g in rec['groups'] for r in g['rows']]
    summ = [f"判定：{rec['verdict']}", rec['sentence']] + [f"{g['name']}：{g['n']}語、月{round(g['vol']):,}回" + (f"、前年比{g['yoy']:+.0f}%" if g.get('yoy') is not None else '') for g in rec['groups']]
    return head, rows, summ, []


def raw_sheets(kind, rec):
    """取得したデータを、加工せずに全項目そのまま表にする（ExcelのRAWシート用）"""
    out = []
    if kind == 'cooccur':
        out.append(['RAW_関連語', [['順位', 'キーワード']] + [[i, w] for i, w in enumerate(rec['raw'], 1)]])
        vs = rec.get('volumes') or []
        def flat(r):
            o = {}
            for k, v in r.items():
                if k in ('keyword', 'monthly_volume', 'monthly_volume_flat', 'rep_info'): continue
                if isinstance(v, dict):
                    for k2, v2 in v.items(): o[f'{k}.{k2}'] = v2 if not isinstance(v2, (dict, list)) else json.dumps(v2, ensure_ascii=False)
                elif isinstance(v, list): o[k] = ' ／ '.join(map(str, v))
                else: o[k] = v
            return o
        fl = [flat(r) for r in vs]
        keys = sorted({k for o in fl for k in o}, key=lambda k: (not k.startswith('ads_metrics'), not k.startswith('intents'), k))
        out.append(['RAW_検索数', [['keyword'] + keys] + [[r['keyword']] + [o.get(k, '') for k in keys] for r, o in zip(vs, fl)]])
        months = sorted({m['month'] for r in vs for m in (r.get('monthly_volume') or [])})
        if months:
            out.append(['RAW_月次', [['keyword'] + months] + [[r['keyword']] + [{m['month']: m.get('total', '') for m in (r.get('monthly_volume') or [])}.get(mo, '') for mo in months] for r in vs]])
        rep = [['keyword', 'rep_info']] + [[r['keyword'], json.dumps(r['rep_info'], ensure_ascii=False)] for r in vs if r.get('rep_info')]
        if len(rep) > 1: out.append(['RAW_代表語', rep])
    elif kind == 'path':
        mx = max((len(p) for p in rec['raw']), default=0)
        out.append(['RAW_経路', [['番号'] + [f'step{k + 1}' for k in range(mx)]] + [[i] + p for i, p in enumerate(rec['raw'], 1)]])
    elif kind == 'aio':
        raw = rec['raw']; raw = raw.get('data', raw) if isinstance(raw, dict) else raw
        body = [['keyword', 'volume', 'collected_at', 'sequence', 'block_no', 'block_type', 'item_no', 'text']]
        refs = [['keyword', 'ref_no', 'title', 'source', 'url', 'snippet']]
        links = [['keyword', 'block_no', 'item_no', 'text', 'url']]
        for it in raw:
            d = it.get('data', {}); kw = it.get('keyword', '')
            for bi, b in enumerate(d.get('text_blocks', []) or [], 1):
                items = [b] if b.get('snippet') else []
                items += b.get('list', []) or []
                for ii, x in enumerate(items, 1):
                    body.append([kw, it.get('volume', ''), it.get('collected_at', ''), d.get('sequence', ''), bi, b.get('type', ''), ii, x.get('snippet', '')])
                    for l in x.get('snippet_links', []) or []:
                        links.append([kw, bi, ii, l.get('text', ''), l.get('url', '')])
            for ri, r in enumerate(d.get('references', []) or [], 1):
                refs.append([kw, ri, r.get('title', ''), r.get('source', ''), r.get('url', ''), r.get('snippet', '')])
        out += [['RAW_AIO本文', body], ['RAW_引用元', refs], ['RAW_本文内リンク', links]]
    return out


def build(proj):
    C = ctx(proj); W = f'{R}/work/{proj}/desk'; os.makedirs(W + '/results', exist_ok=True)
    dk = jl(P(proj) + '/desk.json', {'results': []}); lst = []
    for r in dk['results']:
        rec = json.load(open(f'{R}/{r["data"]}'))
        head, rows, summ, sides = {'cooccur': t_cooccur, 'path': t_path, 'aio': t_aio, 'hyp': t_hyp}[r['kind']](C, rec)
        if r['kind'] == 'hyp':
            meta = [['仮説', r['word']], ['判定', rec['verdict']], ['判定の決まり', f'根拠の言葉{HYP_MIN_WORDS}語以上かつ月{HYP_MIN_VOL:,}回以上。伸びは前年比+{HYP_UP}%以上で伸び、{HYP_DOWN}%以下で縮み、その間は横ばい。比べるときは1.1倍以上で差あり。'],
                    ['まとまりの言葉', ' ／ '.join(f"{g['name']}：{'、'.join(rec['spec'].get('terms', []) if i == 0 else rec['spec']['other']['terms'])}" for i, g in enumerate(rec['groups']))],
                    ['読むときの注意', ' '.join(rec['limits'])], ['案件', C['cfg'].get('service', proj)], ['取得日', r['date']],
                    ['出典', '検索数は ListeningMind のデータ。社外への共有・再配布はしない。']]
            out = dict(r, name='仮説', head=head, rows=rows, summary=summ, sides=[], meta=meta, count=len(rows), raw=[], verdict=rec['verdict'], sentence=rec['sentence'], limits=rec['limits'], groups=[{k: g[k] for k in ('name', 'n', 'vol', 'yoy')} for g in rec['groups']])
            js(f'{W}/results/{r["id"]}.json', out)
            lst.append({k: out[k] for k in ('id', 'kind', 'name', 'word', 'date', 'count', 'verdict')}); continue
        meta = [['調べたこと', KINDS[r['kind']]['name']], ['調べた語', r['word']], ['案件', C['cfg'].get('service', proj)],
                ['取得日', r['date']], ['データの取得', 'ListeningMind ' + rec['calls']],
                ['出典', '検索数・関連語・検索の流れ・AIOは ListeningMind のデータ。社外への共有・再配布はしない。']]
        out = dict(r, name=KINDS[r['kind']]['name'], head=head, rows=rows, summary=summ, sides=sides, meta=meta, count=len(rows),
                   raw=raw_sheets(r['kind'], rec))
        js(f'{W}/results/{r["id"]}.json', out)
        json.dump(rec, open(f'{W}/results/{r["id"]}.raw.json', 'w'), ensure_ascii=False)   # 取得したデータそのもの
        lst.append({k: out[k] for k in ('id', 'kind', 'name', 'word', 'date', 'count')})
    cfg = C['cfg']
    items = answers(proj) if cfg.get('questions') else []
    for it in sorted(items, key=lambda x: NUM.get(x['id'], 99)):
        no = NUM.get(it['id'])
        if not no: continue
        it['title'] = TITLES[it['id']].replace('〇〇', core_word(C))
        it['group'] = next(g for g, qs in MENU if any(q == it['id'] for q, _ in qs))
        meta = [['問い', f'Q{no} {it["title"]}'], ['答え', it.get('headline', '')], ['案件', cfg.get('service', proj)],
                ['データの時点', it.get('data_date', '')], ['データの取得', 'ListeningMind ' + it.get('calls', '')],
                ['出典', '関心の大きさは、Googleで調べられた回数（ListeningMind）をもとにした指標。人数や売上ではない。']]
        rows = len(it['tables'][0]['rows']) if it.get('tables') else 0
        out = {'id': 'ans-' + it['id'], 'kind': 'q', 'name': f'Q{no}', 'word': it['title'], 'date': it.get('data_date', ''),
               'count': rows, 'item': it, 'meta': meta}
        js(f'{W}/results/{out["id"]}.json', out)
        lst.append({k: out[k] for k in ('id', 'kind', 'name', 'word', 'date', 'count')})
    js(f'{W}/results/index.json', lst)
    done = {x['id'][4:] for x in lst if x['kind'] == 'q'}
    menu = [[g, [{'no': NUM[q], 'id': q, 'title': TITLES[q].replace('〇〇', core_word(C)), 'example': ex.replace('〇〇', C['seed']),
                  'answered': q in done, 'na': q in cfg.get('na', [])} for q, ex in qs]] for g, qs in MENU]
    data = {'proj': proj, 'service': cfg.get('service', C['own']), 'lp': cfg.get('lp', ''), 'category': C['category'],
            'own': C['own'], 'rivals': C['rivals'], 'seed': C['seed'], 'dict_status': cfg.get('dict_status', ''),
            'kinds': KINDS, 'results': lst, 'menu': menu,
            'data_date': (C['dict'].get('cache') or {}).get('fetched', '')}
    s = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    tp = open(f'{R}/tools/template.html').read()   # 図の描き方は関心レポートの原本から取る
    charts = tp[tp.index('/* charts */'):tp.index('/* cards */')]
    for f in ('index.html', 'results.html'):
        t = open(f'{HERE}/{f}').read().replace('__DATA__', s).replace('__TITLE__', data['service']).replace('/*__CHARTS__*/', charts)
        open(f'{W}/{f}', 'w').write(t)
    print(W, len(lst), '件の結果')


def core_word(C):
    return C['dict'].get('page', {}).get('q14', {}).get('core') or C['category'].replace('サプリ', '')


def answers(proj):
    """お客さまの関心レポートと同じ集計（run_page.py）を動かし、問いごとの答え・図の設定・根拠を取り出す"""
    import subprocess
    subprocess.run(['python3', f'{R}/tools/run_page.py', proj], check=True, capture_output=True)
    h = open(f'{R}/work/{proj}/index.html').read()
    rep = json.loads(re.search(r'<script id="report" type="application/json">(.*?)</script>', h, re.S).group(1))
    for it in rep['items']: it['data_date'] = rep.get('data_date', '')
    return rep['items']


def words(proj):
    C = ctx(proj)
    print('カテゴリ:', C['seed']); print('自社:', C['own']); print('競合:', '、'.join(C['rivals']))


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    if a[0] == 'add': add(a[1], a[2], a[3], a[4], a[5] if len(a) > 5 else None)
    elif a[0] == 'build': build(a[1])
    elif a[0] == 'words': words(a[1])
    elif a[0] == 'hyp': hyp(a[1], a[2])
    else: sys.exit(__doc__)
