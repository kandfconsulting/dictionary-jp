#!/usr/bin/env python3
"""リポジトリの索引 INDEX.md を作り直す。

使い方: python3 tools/build_index.py [出力先（既定: INDEX.md）]

索引は「どこに何があるか」だけを書く。LMの数値は書かない。
"""
import collections
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# data/ のファイル名の先頭 → 索引に出す種類
KINDS = [
    ("cache", "検索数"),
    ("path", "経路"),
    ("intent", "関連語"),
    ("aio", "AIO"),
    ("serp", "検索結果"),
    ("kwdb", "基本DB"),
]
KIND_ORDER = [k for _, k in KINDS] + ["調査デスク"]

# dictionary-jp の案件名 → lm-cases の案件フォルダ（違うものだけ。None＝なし）
LM_CASES = {
    "lepeel-mamatetsu": "lepeel-mametetsu",
    "eole-gpu": "iore-gpu-server",
    "shiseido-prior": None,
    "ladire": None,
    "ps-hoken": None,
}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def kind_of(fname):
    head = fname.split("_")[0]
    for prefix, label in KINDS:
        if head.startswith(prefix):
            return label
    return "調査デスク"


def short_name(name):
    return re.split(r"[（(]", name or "")[0].strip()


def categories():
    placement = load(os.path.join(ROOT, "common/taxonomy.json")).get("placement", {})
    rows = []
    for d in sorted(glob.glob(os.path.join(ROOT, "categories/*/dict.json"))):
        key = d.split(os.sep)[-2]
        dic = load(d)
        brands = dic.get("brands") or {}
        kinds, months = set(), []
        for f in glob.glob(os.path.join(os.path.dirname(d), "data/*.json")):
            fname = os.path.basename(f)
            kinds.add(kind_of(fname))
            m = re.search(r"(\d{4}-\d{2})\.json$", fname)
            if m:
                months.append(m.group(1))
        top = (placement.get(key) or ["—"])[0]
        rows.append({
            "key": key,
            "name": short_name(dic.get("category")),
            "top": top,
            "brands": len(brands),
            "kinds": "・".join(k for k in KIND_ORDER if k in kinds) or "—",
            "latest": max(months) if months else "—",
        })
    return rows


def projects():
    rows = []
    for b in sorted(glob.glob(os.path.join(ROOT, "projects/*/brand.json"))):
        key = b.split(os.sep)[-2]
        br = load(b)
        files = os.listdir(os.path.dirname(b))
        has = []
        if br.get("brand_terms"):
            has.append("自社語")
        if br.get("kw_rules") or br.get("kw_seeds"):
            has.append("プロセス1の設定")
        if "desk.json" in files:
            has.append("調査ページ")
        if "config.json" in files:
            has.append("問いの設定")
        rows.append({
            "key": key,
            "own": br.get("own_brand", "—"),
            "cat": br.get("category", "—"),
            "has": "・".join(has) or "自社ブランドのみ",
            "lmc": LM_CASES.get(key, key) or "—",
        })
    return rows


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "INDEX.md")
    cats, projs = categories(), projects()
    with_data = [c for c in cats if c["latest"] != "—"]
    by_top = collections.Counter(c["top"] for c in cats)
    today = datetime.date.today().isoformat()

    L = [f"# dictionary-jp 索引（{today} 更新）", "",
         "どこに何があるかだけを書いた一覧です。`python3 tools/build_index.py` で作り直します。手で直さないでください。", "",
         "## 読み方", "",
         "| 知りたいこと | 場所 |", "|---|---|",
         "| 言葉の定義（悩み・選ぶ条件・ブランド） | categories/<カテゴリ>/dict.json |",
         "| 検索数・経路などの数値 | categories/<カテゴリ>/data/ |",
         "| ブランド1件 | `python3 tools/dictionary.py brand <カテゴリ or 案件>/<id>` |",
         "| 案件の辞書（自社を含む） | `python3 tools/dictionary.py compose <カテゴリ> <案件>` |",
         "| 決めたことの記録 | reviews/ |",
         "| 案件のペルソナ・CEP・施策などの出力物 | lm-cases の INDEX.md |", "",
         f"## 取得データのあるカテゴリ（{len(with_data)}／{len(cats)}）", "",
         "| カテゴリ | 名前 | ブランド数 | 取得データ | 最終取得 |", "|---|---|---|---|---|"]
    for c in sorted(with_data, key=lambda c: c["latest"], reverse=True):
        L.append(f"| {c['key']} | {c['name']} | {c['brands']} | {c['kinds']} | {c['latest']} |")

    L += ["", f"## 案件（{len(projs)}）", "",
          "| 案件 | 自社 | カテゴリ | 置いてあるもの | lm-cases の案件 |", "|---|---|---|---|---|"]
    for p in projs:
        L.append(f"| {p['key']} | {p['own']} | {p['cat']} | {p['has']} | {p['lmc']} |")

    L += ["", f"## 定義だけのカテゴリ（{len(cats) - len(with_data)}）", "",
          "取得データはまだありません。大カテゴリごとに並べます。", ""]
    groups = collections.defaultdict(list)
    for c in cats:
        if c["latest"] == "—":
            groups[c["top"]].append(f"{c['name']}（{c['key']}）")
    for top in sorted(groups):
        L.append(f"- **{top}**：" + "、".join(groups[top]))
    L.append("")

    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print(f"{out}: カテゴリ{len(cats)}（取得データあり{len(with_data)}）・案件{len(projs)}")


if __name__ == "__main__":
    main()
