#!/usr/bin/env python3
"""旧サイト（Middleman のビルド結果、master ブランチ）と新サイト（Hugo のビルド結果）を比較する。

使い方:
    python3 scripts/compare-with-old-site.py <旧サイトのディレクトリ> <新サイトのディレクトリ>

確認する内容:
    1. 旧サイトのファイルが、すべて新サイトの同じパスにあること（不要になったものを除く）
       画像などは中身も同じであること
    2. 新サイトにだけあるファイルが、想定したものだけであること
    3. ページのタイトルが旧サイトと同じであること（意図して変えたものを除く）
    4. 全記事で、見出しの ID、本文のテキスト、要素の数が旧サイトと同じであること
       （意図した差分は KNOWN_POST_DIFFS に理由つきで列挙する）
    5. 新サイト内のリンクと画像の参照先（/ で始まるもの）がすべて存在すること
       記事内の #見出し へのリンク先が存在すること

想定外の差分が 1 件でもあれば終了コード 1 で終わる。標準ライブラリだけで動く。
切り替えが済んだら、このスクリプトは削除する（移行計画 PR-4）。
"""

import html
import os
import re
import sys
import urllib.parse
from html.parser import HTMLParser

# 旧サイトにあって、新サイトでは不要になったもの（移行計画 12章 50、51 番）
OLD_IGNORED = [
    re.compile(r"^(css|js|fonts)/"),
    re.compile(r"(^|/)\.htaccess$"),
    re.compile(r"\.gz$"),
]

# 新サイトにだけあってよいもの（移行計画 12章 12 番）
NEW_ONLY_ALLOWED = [
    re.compile(r"^blog/index\.html$"),                 # 全記事一覧
    re.compile(r"^blog/page/\d+/index\.html$"),        # そのページ送り
    re.compile(r"^blog/tags/index\.html$"),            # タグ一覧
    re.compile(r"^(.+/)?page/1/index\.html$"),         # 1 ページ目への転送ページ
    re.compile(r"^css/main\.min\.[0-9a-f]+\.css$"),    # 新しい CSS
    re.compile(r"^fonts/[^/]+\.woff2$"),               # 自サイトに置く書体（PR-2a）
    re.compile(r"^fonts/OFL-[a-z-]+\.txt$"),          # 書体のライセンス（PR-2a）
    re.compile(r"^privacy/index\.html$"),              # アクセス解析の説明ページ（PR-2b）
    re.compile(r"^js/[^/]+\.js$"),                     # GA4 の初期化コード（PR-2b）
]

# 中身まで同じであることを確かめるファイル
BINARY_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg", ".webp")

# タイトルの意図した変更
# - アーカイブ: 旧サイトのタイトルが「の記事」になる不具合の修正（移行計画 12章 5 番）
# - タグ PSP(Vita): 表記を PSP Vita に変更（移行計画 Q4）
def expected_title(path, old_title):
    if re.match(r"^blog/\d{4}/(\d{2}/(\d{2}/)?)?(page/\d+/)?index\.html$", path):
        m = re.match(r"^blog/(\d{4})/(?:(\d{2})/(?:(\d{2})/)?)?", path)
        y, mo, d = m.groups()
        label = f"{y}年" + (f"{mo}月" if mo else "") + (f"{d}日" if d else "")
        return f"{label}の記事 - yuukiar.co"
    if path.startswith("blog/tags/psp-vita/"):
        return old_title.replace("PSP(Vita)", "PSP Vita")  # 移行計画 Q4（URL は変えずに表記だけ変更）
    return old_title

# 記事本文の意図した差分。キーは記事のパス、値は {確認項目: 理由}。
# 確認項目: "text"（本文のテキスト）、"ids"（見出し ID）、"count:<タグ名>"（要素の数）
KNOWN_POST_DIFFS = {
    "blog/2012/10/10/Webstagram-blog-parts-for-instagram/index.html": {
        "text": "表示されなくなっていた http の iframe 2 件をリンクに置き換えた（移行計画 Q6）",
        "count:a": "同上（リンク 2 件が増えた）",
        "count:iframe": "同上",
    },
    "blog/2013/01/18/buy-appress-ebooks/index.html": {
        "text": "表示されなくなっていた Amazon の iframe をリンクに置き換えた（移行計画 Q6）",
        "count:a": "同上（リンク 1 件が増えた）",
        "count:iframe": "同上",
    },
    "blog/2013/01/06/download-psp-game-on-umd-passport/index.html": {
        "text": "旧サイトではリストにならず「*」がそのまま表示されていた。新サイトでは箇条書きとして表示される",
        "count:li": "同上",
    },
    "blog/2015/05/28/setup-zsh-tmux-on-cygwin-gnupack/index.html": {
        "text": "旧サイトでは入れ子のリストが崩れ「1.」がそのまま表示されていた。インデントを直して箇条書きとして表示される",
        "count:li": "同上",
    },
}


POST_PATH = re.compile(r"^blog/\d{4}/\d{2}/\d{2}/[^/]+/index\.html$")
COUNTED_TAGS = ["a", "img", "li", "pre", "code", "table", "blockquote", "h1", "h2", "h3", "h4", "h5", "h6", "iframe", "script"]


def list_files(root):
    out = set()
    for d, _, files in os.walk(root):
        if "/.git" in d or d.endswith(".git"):
            continue
        for f in files:
            out.add(os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/"))
    return out


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def title_of(doc):
    m = re.search(r"<title>(.*?)</title>", doc, re.S | re.I)
    return html.unescape(m.group(1)).strip() if m else None


class Collector(HTMLParser):
    """要素の数、見出しの ID、テキストを集める。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.counts = {t: 0 for t in COUNTED_TAGS}
        self.ids = []
        self.text = []
        self.in_script = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.in_script = True
        if tag in self.counts:
            self.counts[tag] += 1
        if re.fullmatch(r"h[1-6]", tag):
            self.ids.append(dict(attrs).get("id"))

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.in_script = False

    def handle_data(self, data):
        if not self.in_script:  # スクリプトの中身は本文のテキストに含めない
            self.text.append(data)

    def result(self):
        return self.counts, self.ids, re.sub(r"\s+", "", "".join(self.text))


class LinkCollector(HTMLParser):
    """リンク（href、src）と要素の id を集める。圧縮して引用符を省いた HTML でも動くように、正規表現ではなく構文解析で読む。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.refs = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("href", "src") and v:
                self.refs.append(v)
            elif k == "id" and v:
                self.ids.add(v)


def links(doc):
    c = LinkCollector()
    c.feed(doc)
    c.close()
    return c


class BodyExtractor(HTMLParser):
    """新サイトの記事本文（data-article-body 属性を持つ要素の中身）を取り出す。"""

    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.depth = 0
        self.start = None
        self.end = None
        self.lines = None

    def handle_starttag(self, tag, attrs):
        if self.start is None and "data-article-body" in dict(attrs):
            self.start = self.getpos()
            self.depth = 1
            self.start_len = len(self.get_starttag_text())
        elif self.depth and tag not in self.VOID:
            self.depth += 1

    def handle_endtag(self, tag):
        if self.depth and tag not in self.VOID:
            self.depth -= 1
            if self.depth == 0 and self.end is None:
                self.end = self.getpos()


def offset(doc, pos):
    line, col = pos
    lines = doc.split("\n")
    return sum(len(l) + 1 for l in lines[: line - 1]) + col


def new_body(doc):
    p = BodyExtractor()
    p.feed(doc)
    if p.start is None or p.end is None:
        return None
    return doc[offset(doc, p.start) + p.start_len: offset(doc, p.end)]


def old_body(doc):
    # 旧サイトの記事本文は、本文上の共有ボタン（最後が Pocket）の後から、本文下の共有ボタンの前まで
    m = re.search(r"<div class=pocket>.*?</div>\s*</div>(.*)<div class=share>", doc, re.S)
    return m.group(1) if m else None


def analyze(fragment):
    c = Collector()
    c.feed(fragment)
    c.close()
    return c.result()


def main(old_root, new_root):
    errors = []
    notes = []
    old_files = {f for f in list_files(old_root) if not any(p.search(f) for p in OLD_IGNORED)}
    new_files = list_files(new_root)

    # 1. 旧サイトのファイルが新サイトにあるか
    for f in sorted(old_files - new_files):
        errors.append(f"[ファイルがない] {f}")
    for f in sorted(old_files & new_files):
        if f.lower().endswith(BINARY_EXTENSIONS):
            with open(os.path.join(old_root, f), "rb") as a, open(os.path.join(new_root, f), "rb") as b:
                if a.read() != b.read():
                    errors.append(f"[中身が違う] {f}")

    # 2. 新サイトにだけあるファイル
    for f in sorted(new_files - list_files(old_root)):
        if not any(p.search(f) for p in NEW_ONLY_ALLOWED):
            errors.append(f"[想定外の新しいファイル] {f}")

    # 3. タイトル
    html_files = sorted(f for f in old_files & new_files if f.endswith(".html"))
    for f in html_files:
        old_doc = read(os.path.join(old_root, f))
        new_doc = read(os.path.join(new_root, f))
        if re.search(r'http-equiv="?refresh', new_doc, re.I):
            continue  # 転送ページ（/info/ など）
        want = expected_title(f, title_of(old_doc))
        got = title_of(new_doc)
        if want != got:
            errors.append(f"[タイトル] {f}: 期待「{want}」 実際「{got}」")

    # 4. 記事本文
    posts = [f for f in html_files if POST_PATH.match(f)]
    for f in posts:
        ob = old_body(read(os.path.join(old_root, f)))
        nb = new_body(read(os.path.join(new_root, f)))
        if ob is None or nb is None:
            errors.append(f"[本文を取り出せない] {f}")
            continue
        (oc, oids, otext), (nc, nids, ntext) = analyze(ob), analyze(nb)
        known = KNOWN_POST_DIFFS.get(f, {})
        found = {}
        if oids != nids:
            found["ids"] = f"旧 {oids} / 新 {nids}"
        if otext != ntext:
            i = next((k for k, (a, b) in enumerate(zip(otext, ntext)) if a != b), min(len(otext), len(ntext)))
            found["text"] = f"{i} 文字目から違う（旧「{otext[max(0, i - 15):i + 25]}」 新「{ntext[max(0, i - 15):i + 25]}」）"
        for t in COUNTED_TAGS:
            if oc[t] != nc[t]:
                found[f"count:{t}"] = f"旧 {oc[t]} / 新 {nc[t]}"
        for k, v in found.items():
            if k in known:
                notes.append(f"[意図した差分] {f} {k}: {known[k]}")
            else:
                errors.append(f"[本文の差分] {f} {k}: {v}")
        for k in known:
            if k not in found:
                notes.append(f"[差分の記載が古い] {f} {k}: 差分がなくなった。KNOWN_POST_DIFFS から外す")
        # 記事内の #見出し へのリンク

    # 5. 新サイト内のリンク切れ
    #    #見出し へのリンクは、リンク先のページにその id があるかも確かめる
    #    旧サイトの同じページでも切れていたリンクは、記事の内容を変えない方針のためそのままにし、記録だけする
    page_ids = {}

    def ids_of(root, path):
        key = (root, path)
        if key not in page_ids:
            full = os.path.join(root, path)
            page_ids[key] = links(read(full)).ids if os.path.exists(full) else None
        return page_ids[key]

    old_refs = {}

    def old_links_of(page):
        # 旧サイトのページにあったリンクを (パス, #の後ろ) の組で返す
        if page not in old_refs:
            refs = set()
            for ref in links(read(os.path.join(old_root, page))).refs:
                ref = re.sub(r"^https?://yuukiar\.co", "", ref)
                if ref.startswith("#"):
                    ref = "/" + page[: -len("index.html")] + ref
                if not ref.startswith("/") or ref.startswith("//"):
                    continue
                r, _, frag = ref.partition("#")
                r = urllib.parse.unquote(r.split("?")[0]).lstrip("/")
                if r == "" or r.endswith("/"):
                    r += "index.html"
                refs.add((r, urllib.parse.unquote(frag) if frag else None))
            old_refs[page] = refs
        return old_refs[page]

    def broken_in_old_too(page, path, fragment):
        if not os.path.exists(os.path.join(old_root, page)):
            return False
        if (path, fragment) not in old_links_of(page):
            return False  # 旧サイトのこのページには、このリンクがなかった
        if not os.path.exists(os.path.join(old_root, path)):
            return True
        if fragment is None or not path.endswith(".html"):
            return False
        return fragment not in ids_of(old_root, path)

    fragments = 0
    for f in sorted(n for n in new_files if n.endswith(".html")):
        for ref in links(read(os.path.join(new_root, f))).refs:
            if ref.startswith("#"):
                ref = "/" + f[: -len("index.html")] + ref if f.endswith("index.html") else "/" + f + ref
            if not ref.startswith("/") or ref.startswith("//"):
                continue
            ref, _, fragment = ref.partition("#")
            ref = ref.split("?")[0]
            path = urllib.parse.unquote(ref).lstrip("/")
            if path == "" or path.endswith("/"):
                path += "index.html"
            fragment = urllib.parse.unquote(fragment) if fragment else None
            if path in new_files and fragment and path.endswith(".html"):
                fragments += 1
                if fragment not in ids_of(new_root, path):
                    if broken_in_old_too(f, path, fragment):
                        notes.append(f"[旧サイトでも切れていたリンク] {f}: {ref}#{fragment}")
                    else:
                        errors.append(f"[見出しへのリンク切れ] {f}: {ref}#{fragment}")
            if path not in new_files:
                if broken_in_old_too(f, path, None):
                    notes.append(f"[旧サイトでも切れていたリンク] {f}: {ref}")
                else:
                    errors.append(f"[リンク切れ] {f}: {ref}")

    print(f"旧サイトのファイル {len(old_files)} 件、うち HTML {len(html_files)} 件、記事 {len(posts)} 件、見出しへのリンク {fragments} 件を確認しました。")
    for n in notes:
        print(n)
    if errors:
        print(f"\n想定外の差分が {len(errors)} 件あります。")
        for e in errors:
            print(e)
        return 1
    print("想定外の差分はありません。")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
