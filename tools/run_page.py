#!/usr/bin/env python3
"""案件のページを作る。使い方: python3 tools/run_page.py <案件名>（projects/ の下のフォルダ名）
カテゴリ辞書（categories/<カテゴリ>/dict.json）＋自社ブランド（projects/<案件>/brand.json）＋最新の検索数（data/cache_*.json）を
work/<案件>/ に組み立て、lmq.py と build_page.py でページ（work/<案件>/index.html）を作る。work/ はコミットしない。"""
import json,sys,os,glob,shutil,subprocess
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
proj=sys.argv[1]; P=f'{R}/projects/{proj}'
brand=json.load(open(f'{P}/brand.json')); cfg=json.load(open(f'{P}/config.json'))
C=f"{R}/categories/{brand['category']}"; W=f'{R}/work/{proj}'; os.makedirs(W,exist_ok=True)
d=json.load(open(f'{C}/dict.json'))
ob=d['brands'][brand['own_brand']]; ob['own']=True
if brand.get('url'): ob['url']=brand['url']
for k,v in brand.items():
    if k not in ('own_brand','url','own','category'): d[k]=v
caches=sorted(glob.glob(f'{C}/data/cache_*.json'))
if caches: d['cache']=json.load(open(caches[-1]))
json.dump(d,open(f'{W}/dict.json','w'),ensure_ascii=False)
for f in glob.glob(f'{C}/data/*.json'): shutil.copy(f,W)
open(f'{W}/empty.json','w').write('[]')
shutil.copy(f'{R}/tools/lmq.py',W)
for q in cfg['questions']: q['args']=[a[5:] if a.startswith('data:') else a for a in q['args']]
cfg.update(dict=f'{W}/dict.json',workdir=W,lmq=f'{W}/lmq.py')
json.dump(cfg,open(f'{W}/config.json','w'),ensure_ascii=False)
subprocess.run(['python3',f'{R}/tools/build_page.py',f'{W}/config.json',f'{R}/tools/template.html',f'{W}/index.html'],check=True)
