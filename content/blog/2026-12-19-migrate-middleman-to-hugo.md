---
title: "Middleman から Hugo へブログを移行しました"
date: 2026-12-19T08:30:00+09:00
slug: "migrate-middleman-to-hugo"
tags: ["Hugo", "GitHub Pages", "GitHub Actions"]
---

このブログはMiddleman 3.3とGitHub Pagesで構築していましたが、Hugoに移行しました。

最後に記事を書いたのが2015年なので、だいぶ久しぶりの更新になります。
Middlemanのほうはその頃からまったく手を入れていなかったので、Rubyのバージョンも含めて依存しているgemがかなり古いままになっていました。
構築が古いままだとセキュリティ的にもあまりよろしくないので、このタイミングで作り直すことにしました。

移行先は、保守の手間が少ないことを一番に考えてHugoにしています。
Hugoはバイナリ1つで動くので、Rubyやgemのバージョンを気にしなくてよいのが大きいですね。

[以前の記事](/blog/2014/08/24/architect-middleman-github-pages-html/)ではMiddlemanでの構成を紹介したので、今回はその続編として、Hugoに移行した後の構成をまとめておきます。

## 移行後の構成

Hugoのバージョンは **v0.172.3**（standard版）です。
テーマは入れずにレイアウトを全部自前で用意していて、JavaScriptもGoogle Analyticsの読み込み以外は使っていません。

### ディレクトリのツリー

```text
yuuki-arc.github.io
├── hugo.toml
├── README.md
├── .github
│   ├── dependabot.yml
│   └── workflows
│       └── build.yml
├── assets
│   ├── css
│   │   └── main.css
│   └── icons
│       ├── ***.svg
│       └── ...
├── content
│   ├── _index.md
│   ├── privacy.md
│   ├── apps
│   │   ├── _index.md
│   │   └── mikumo-burst.md
│   └── blog
│       ├── _content.gotmpl
│       ├── _index.md
│       ├── yyyy-mm-dd-title.md
│       └── ...
├── layouts
│   ├── baseof.html
│   ├── home.html
│   ├── page.html
│   ├── section.html
│   ├── archive.html
│   ├── taxonomy.html
│   ├── term.html
│   ├── 404.html
│   ├── home.feed.xml
│   ├── robots.txt
│   ├── _markup
│   │   ├── render-heading.html
│   │   └── render-link.html
│   └── _partials
│       ├── head.html
│       ├── csp.html
│       ├── sidebar.html
│       ├── post-list.html
│       ├── post-meta.html
│       ├── lead-image.html
│       ├── pagination.html
│       ├── share.html
│       ├── enhance-content.html
│       ├── zoom.html
│       └── ...
├── static
│   ├── CNAME
│   ├── fonts
│   │   └── ***.woff2
│   ├── img
│   │   ├── yyyy-mm-dd
│   │   │   └── ***.png
│   │   └── ...
│   └── js
│       └── ga.js
└── public
    └── ***
```

Middlemanのときと比べると、`source` 以下にまとまっていたものが `content`（記事）、`layouts`（テンプレート）、`assets`（CSSなど加工するもの）、`static`（そのまま公開するもの）に分かれた形です。
`public` はビルド結果の出力先で、リポジトリには入れていません。

テンプレートの拡張子はerbからhtmlになり、Goのテンプレート構文で書きます。
パーシャルは `layouts/_partials` に置き、`{{ partial "sidebar.html" . }}` のように呼び出します。

### テンプレートのつながり

ページを表示するときに、どのテンプレートとパーシャルがどう組み合わさるかを図にしてみました。

Middlemanでは `layout.erb` の中で `yield` していたところが、Hugoでは `baseof.html` に `{{ block "main" . }}` を書いておき、各ページのテンプレート側で `{{ define "main" }}` を書いて中身を差し込む形になります。


#### トップ（記事一覧）
![記事一覧ページのレイアウト構成](/img/2026-12-19/article_list.png)


#### 記事ページ
![記事詳細ページのレイアウト構成](/img/2026-12-19/article.png)


### デザイン

MiddlemanのころはBootstrapテーマに手を加えて使っていましたが、今回はそのファイルは使わず、CSSをゼロから書き直しました。
見た目は昔の配色とレイアウトをなるべく再現していて、そのうえでCSSだけでインタラクティブでリッチなUIに仕上げています。
（このUIまわりの話は書き出すと長くなるので、次の記事で書こうと思います）

CSSフレームワークとjQueryもやめて、素のHTMLとCSSだけにしています。
アイコンはFont Awesome FreeのSVGを、フォントはOpen SansとNunitoを自サイトに置いて使っています。

## 移行でやったこと

移行作業で手を動かしたことを、ざっと並べるとこんな感じです。

* URLを以前のサイトと同じにする
  - パーマリンク設定（`hugo.toml` の `[permalinks]`）で `/blog/yyyy/mm/dd/slug/` の形を維持
  - 年・月・日のアーカイブページを記事のファイル名から生成（Content adapter の `_content.gotmpl`）
  - 見出しのIDを以前と同じ形で出力（render hookの `render-heading.html`）
  - 画像を以前の `/blog/images/` のパスでも出力（`module.mounts`）
  - フィード（`/feed.xml`）を以前と同じAtom形式で出力
* GitHub Pages
  - GitHub Actionsでビルドとデプロイ（developブランチへのpushで自動公開）
  - Hugoはチェックサムで検証した公式の配布物を使う
  - Dependabotで使っているActionsの更新を通知
* Hugoにおける実装
  - ページネーション
  - タグ機能
  - 関連記事（Hugo標準のRelated Content）
  - 前後の記事へのリンク
  - サイトマップ、robots.txt
  - 404ページ
  - メタタグ、OGP
  - Google Analytics 4
  - Content-Security-Policy（metaタグで指定）
  - Googleサイト内検索のフォーム（スクリプトを読み込まない形）
  - 共有ボタン（X、Facebook、はてなブックマーク）

いちばん手間がかかったのはURLを以前と同じにするところでした。
見出しのIDやアーカイブのURLなど細かいところまで合わせたかったので、以前のサイトのHTMLと新しいビルド結果を突き合わせて、全ページ同じURLになっていることを確認しながら進めました。

ちなみに、括弧を含むタグ名（`PSP(Vita)` など）はURLの上書きがうまく効かなかったので、タグ名のほうを変えています。

## やめたもの

### コメント欄

Disqusは前のサイトの時点ですでに外していたので、今回もコメント欄は付けていません。

### Pt engine、Google+、Pocket

ヒートマップ解析のPt engineは今回で外して、解析まわりはGoogle Analytics 4に一本化しました。
共有ボタンにあったGoogle+とPocketは、どちらもサービスが終了しているので外しています。

## 以前の「今後導入予定」のその後

以前の記事で「今後導入予定」としてTravis CIを挙げていたのですが、12年越しにGitHub ActionsでCIが入りました。
PRを出すとビルドが走り、developにマージすると自動で公開されるので、以前のように手元のMacからデプロイする必要がなくなりました。

erbからslimへの変更は、Hugoに移行したのでなくなりました。

これでひと通り移行が終わりました。11年ぶりの大掃除という感じで、だいぶすっきりしました。
