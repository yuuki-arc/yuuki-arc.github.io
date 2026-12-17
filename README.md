# yuukiar.co

[yuukiar.co](https://yuukiar.co/) のソースです。[Hugo](https://gohugo.io/) でビルドします。

## 必要なもの

- Hugo v0.172.3（standard 版で可。テーマや外部パッケージへの依存はありません）

## ローカルで確認する

```
hugo server
```

http://localhost:1313/ で確認できます。

## 記事を書く

`content/blog/` に `YYYY-MM-DD-slug.md` という名前でファイルを作ります。

```
---
title: "記事タイトル"
date: 2026-01-01T12:00:00+09:00
slug: "slug"
tags: ["Mac", "Hugo"]
---

本文（Markdown）
```

- 記事の URL は `/blog/YYYY/MM/DD/slug/` になります。
- 画像は `static/img/YYYY-MM-DD/` に置き、`![説明](/img/YYYY-MM-DD/file.png)` で参照します。
- 年・月・日のアーカイブページはファイル名の日付から自動で作られます（`content/blog/_content.gotmpl`）。

## 構成

| パス | 内容 |
| --- | --- |
| `hugo.toml` | サイト設定。URL の形式は旧サイト（Middleman）と同じにしてあります |
| `content/` | 記事（`blog/`）とアプリ紹介ページ（`apps/`） |
| `layouts/` | テンプレート |
| `assets/css/main.css` | スタイルシート |
| `static/` | 画像、CNAME などそのまま公開されるファイル |

## デザイン

旧サイト（2014〜2015 年）の構成、配色、書体を踏襲しています。CSS フレームワークと JavaScript は使っていません。

| パス | 内容 |
| --- | --- |
| `assets/css/main.css` | スタイルシート（配色は先頭の `:root` にまとめてある）。動きは CSS だけで付けている |
| `static/fonts/` | 書体（Open Sans、Nunito。SIL Open Font License 1.1、ライセンス文も同じ場所） |
| `assets/icons/` | アイコン（Font Awesome Free の SVG、CC BY 4.0。フッターにクレジットを表示） |
| `layouts/_markup/render-link.html` | 記事内の外部サイトへのリンクを新しいタブで開く |

## アクセス解析とセキュリティ設定

- アクセス解析は Google Analytics 4。`hugo.toml` の `params.ga4MeasurementID` に測定 ID（`G-` で始まる）を入れると有効になる。空なら計測タグを出さない
- 計測タグは本番ビルド（`hugo` コマンド）のときだけ出力し、さらに `static/js/ga.js` がホスト名 `yuukiar.co` のときだけ読み込む。`hugo server` や PR のビルド結果では計測しない
- 測定 ID を入れると、フッターに説明ページ（`/privacy/`、`content/privacy.md`）へのリンクが出る
- 各ページは `<meta>` の Content-Security-Policy で、読み込めるスクリプトや画像の取得先を自サイトと Google Analytics に限っている（`layouts/_partials/csp.html`）
- X や Facebook の投稿を埋め込む記事だけ、前付けに `embeds: ["x"]` または `embeds: ["facebook"]` を書いて取得先を追加で許可する。YouTube の埋め込みは全ページで許可している

## ビルド

```
hugo --minify
```

`public/` に出力されます。

## ビルド確認（CI）

PR を出したときと develop に push したとき、GitHub Actions（`.github/workflows/build.yml`）が次を行います。デプロイはしません。

- Hugo でビルドする。警告が 1 件でもあれば失敗にする
- 旧サイト（master ブランチの HTML）と比較する（`scripts/compare-with-old-site.py`）
- ビルド結果を Actions の実行結果に保存する（7 日間。画面の Artifacts から `site` をダウンロードできる）

手元で比較する場合:

```
git worktree add /tmp/old-site master
hugo --minify
python3 scripts/compare-with-old-site.py /tmp/old-site public
```

比較スクリプトは、旧サイトにあったページ、画像、見出しの ID、記事の本文が新サイトでも同じかを確かめ、想定外の差分があれば失敗します。意図した差分はスクリプト内の `KNOWN_POST_DIFFS` に理由とともに書いてあります。サイトの切り替えが済んだら削除します。

## デプロイ

今は手動実行だけです（push での自動デプロイは、Pages の公開元を GitHub Actions に切り替えたあとに有効にします）。

1. GitHub の Actions タブで「ビルドとデプロイ」を選ぶ
2. 「Run workflow」でブランチに `develop` を指定して実行する（ほかのブランチではビルドだけで、公開されない）
3. ビルド、旧サイトとの比較が通ると GitHub Pages に公開される

使うアクションの更新は Dependabot（`.github/dependabot.yml`）が週に 1 回 PR で知らせます。
