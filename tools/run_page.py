#!/usr/bin/env python3
"""案件のページを作る。使い方: python3 tools/run_page.py <案件名>（projects/ の下のフォルダ名）
カテゴリ辞書＋自社ブランド＋最新の検索数を work/<案件>/ に組み立て（dictionary.py compose）、
lmq.py と build_page.py でページ（work/<案件>/index.html）を作る。work/ はコミットしない。"""
import json, sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dictionary
R = dictionary.R
proj = sys.argv[1]; P = f'{R}/projects/{proj}'
brand = json.load(open(f'{P}/brand.json')); cfg = json.load(open(f'{P}/config.json'))
W = dictionary.compose(brand['category'], proj)
for q in cfg['questions']:
    q['args'] = [a[5:] if a.startswith('data:') else a for a in q['args']]
cfg.update(dict=f'{W}/dict.json', workdir=W, lmq=f'{W}/lmq.py')
json.dump(cfg, open(f'{W}/config.json', 'w'), ensure_ascii=False)
subprocess.run(['python3', f'{R}/tools/build_page.py', f'{W}/config.json', f'{R}/tools/template.html', f'{W}/index.html'], check=True)
