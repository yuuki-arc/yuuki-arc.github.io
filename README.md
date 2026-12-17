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

## ビルド

```
hugo --minify
```

`public/` に出力されます。
