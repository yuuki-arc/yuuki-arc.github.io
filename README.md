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
| `assets/icons/` | アイコン（Font Awesome Free の SVG、CC BY 4.0。クレジットは About this site のページに表示） |
| `layouts/_markup/render-link.html` | 記事内の外部サイトへのリンクを新しいタブで開く |

## アクセス解析とセキュリティ設定

- アクセス解析は Google Analytics 4。`hugo.toml` の `params.ga4MeasurementID` に測定 ID（`G-` で始まる）を入れると有効になる。空なら計測タグを出さない
- 計測タグは本番ビルド（`hugo` コマンド）のときだけ出力し、さらに `static/js/ga.js` がホスト名 `yuukiar.co` のときだけ読み込む。`hugo server` や PR のビルド結果では計測しない
- アクセス解析と素材のクレジットは「About this site」（`/privacy/`、`content/privacy.md`）に書いてあり、フッターからリンクしている
- 各ページは `<meta>` の Content-Security-Policy で、読み込めるスクリプトや画像の取得先を自サイトと Google Analytics に限っている（`layouts/_partials/csp.html`）
- X や Facebook の投稿を埋め込む記事だけ、前付けに `embeds: ["x"]` または `embeds: ["facebook"]` を書いて取得先を追加で許可する。YouTube の埋め込みは全ページで許可している

## ビルド

```
hugo --minify
```

`public/` に出力されます。

## ビルド確認とデプロイ（GitHub Actions）

`.github/workflows/build.yml` が次を行います。

- PR を出したとき: Hugo でビルドする。警告が 1 件でもあれば失敗にする。デプロイはしない
- develop にマージ（push）したとき: ビルドして GitHub Pages に公開する。反映まで数分（Pages は最大 10 分キャッシュする）
- 手動で公開し直すとき: Actions タブで「ビルドとデプロイ」を選び、「Run workflow」で `develop` を指定する

どの実行でも、ビルド結果を Actions の実行結果に 7 日間保存します（画面の Artifacts から `site` をダウンロードできる）。

使うアクションの更新は Dependabot（`.github/dependabot.yml`）が週に 1 回、develop 向けの PR で知らせます。ビルドが通ればマージして構いません。

Hugo を上げるときは、ワークフローの `HUGO_VERSION` と `HUGO_SHA256` を変えます（手順はファイル内のコメント）。

## 運用

- 記事を書く: develop からブランチを作り、記事を足して develop 向けに PR を出す。ビルドが通ったらマージすると公開される
- develop に入った内容はそのまま公開される。書きかけの記事は前付けに `draft: true` を付けるか、別ブランチで書く
- 日付が未来の記事は、その日時を過ぎたあとの最初のビルドまで公開されない（予約投稿の仕組みはない）。公開したいときは、その日時を過ぎてから Actions の「Run workflow」で公開し直す
- 公開の設定: Settings → Pages の Source は「GitHub Actions」。Custom domain は `yuukiar.co`、Enforce HTTPS はオン
- 公開がおかしくなったとき: 直前の PR を Revert して develop にマージすると、ひとつ前の状態で公開し直される
- 旧サイト（Middleman のビルド結果）は master ブランチに残っている。Settings → Pages の Source を「Deploy from a branch」、`master`、`/ (root)` にすると旧サイトに戻る
