---
title: "ブログのHugo移行で取り入れた、CSSだけで作るモダンなUI"
date: 2026-12-20T15:53:00+09:00
slug: "modern-design-with-css"
tags: ["CSS", "View Transitions", "Hugo"]
---

[前回の記事](/blog/2026/12/19/migrate-middleman-to-hugo/)でブログをHugoに移行した話を書きましたが、移行と合わせてデザインのほうにも手を入れました。

配色やレイアウトは昔のデザインのままにしたのですが、それだけだとさすがに見た目が当時のままなので、
最近のブログ（Astro製のテーマなど）によくあるような動きを取り入れて、インタラクティブでリッチなUIに寄せています。

ここでは、どういう動きをどういう技術で取り入れたかについて書いていきます。
なお、ここに書いている内容は記事を公開した時点のものです。今後サイトを更新していくなかで、実際の作りと違ってくるところがあるかもしれません。

## 方針

動きを付けるにあたって、下記の3つを決めておきました。

* JavaScriptは使わず、CSSとHTMLだけで実現する
* 未対応のブラウザーでは動かないだけで、表示は崩れないようにする
* OSで「視差効果を減らす」（アニメーションを減らす）設定にしている人には動かさない

最近のCSSはかなりできることが増えていて、ひと昔前ならjQueryで書いていたような動きもほとんどCSSだけで済んでしまいます。

3つ目は `prefers-reduced-motion` というメディアクエリで判定できるので、動きに関するCSSはすべてこの中にまとめました。

```css
@media (prefers-reduced-motion: no-preference) {
  /* 動きはすべてここに書く */
}
```

## 1. ページ切り替えのアニメーション（View Transitions）

いちばんモダンに見えるのはこれかなと思います。
ページを移動するときに、今のページが左へ流れて、次のページが右から入ってくる、という切り替え方です。

これまでページ間のアニメーションはSPAでないと難しかったのですが、**View Transitions** を使うと普通のページ遷移でもアニメーションできます。
CSSに下記を書くだけで、同じサイト内のページ移動がフェードで切り替わるようになります。

```css
@view-transition { navigation: auto; }
```

切り替えの動きは `::view-transition-old(root)`（前のページ）と `::view-transition-new(root)`（次のページ）にアニメーションを指定して変えられます。

```css
::view-transition-old(root) { animation: .28s ease both slide-out; }
::view-transition-new(root) { animation: .36s ease both slide-in; }

@keyframes slide-out { to { opacity: 0; transform: translateX(-40px); } }
@keyframes slide-in { from { opacity: 0; transform: translateX(40px); } }
```

ナビバーには `view-transition-name` を付けておくと、ページ全体とは別扱いになって、切り替え中もナビバーは動かずに固定されたままになります。

### 記事タイトルと画像がつながって動く

View Transitionsにはもう1つ便利な使い方があって、前後のページで同じ `view-transition-name` を持つ要素があると、その要素の位置と大きさがつながってアニメーションします。

これを使って、記事一覧で記事を選ぶと、一覧のタイトルとサムネイル画像がそのまま記事ページの見出しと画像の位置へ移動するようにしました。
（記事ページから一覧に戻ると、逆向きに動きます）

名前はページ内で一意である必要があるので、Hugoのテンプレートで記事のURLから名前を作り、CSS変数で渡す形にしました。

```go-html-template
{{- $id := md5 .RelPermalink | truncate 12 "" -}}
<article class="post" style="--vt-title: t-{{ $id }};">
```

```css
.post .post-title { view-transition-name: var(--vt-title, none); }
```

ちなみに、移る先の画像の読み込みが間に合わないと画像が一瞬灰色に透けて見えることがあったので、
移る前の画像は薄めずにそのまま動かすようにしています。

## 2. スクロールに合わせた動き（Scroll-driven Animations）

スクロールに合わせて動かすものは、JavaScriptでスクロール位置を監視して書くのがよくあるやり方でしたが、
今は `animation-timeline` を使うとCSSだけで書けます。

このブログで使っているのは下記の4つです。

* 記事や枠が、画面に入ってきたときにふわっと現れる
* 下へスクロールするとナビバーが少し細くなり、影が付く
* 記事ページのナビバーの下端に、読み進めた割合だけ伸びる白い線（読書進捗バー）を出す
* 少しスクロールしたら「ページの先頭へ」ボタンが現れる

たとえば読書進捗バーは次のように書いています。
ページ全体のスクロール量（`scroll(root)`）に合わせて、横幅を0から100%まで伸ばすだけです。

```css
.reading-progress {
  animation: progress linear both;
  animation-timeline: scroll(root);
}
@keyframes progress { from { transform: scaleX(0); } to { transform: scaleX(1); } }
```

画面に入ってきたときに現れるものは、要素が画面に見えている範囲（`view()`）に合わせます。

```css
.post-summary {
  animation: fade-in-up linear both;
  animation-timeline: view();
  animation-range: entry 0% entry 40%;
}
```

未対応のブラウザーで要素が透明のまま表示されなくなると困るので、これらは `@supports (animation-timeline: view())` で囲んでいます。

## 3. 一覧が時間差で並ぶ

記事一覧を開いたときに、先頭の記事から順番に、ちょっとずつ遅れて現れます。
これは定番の方法で、`nth-child` で記事ごとに `animation-delay` をずらしているだけです。

```css
.post-summary:nth-child(-n+4) { animation: .6s ease both fade-in-up; }
.post-summary:nth-child(2) { animation-delay: .08s; }
.post-summary:nth-child(3) { animation-delay: .16s; }
.post-summary:nth-child(4) { animation-delay: .24s; }
```

## 4. カーソルを載せたときの動き

一覧の記事にカーソルを載せると、タイトルの下線が右端まで伸びて、サムネイル画像が少しだけ拡大します。
タグや共有ボタンはカーソルを載せると少し浮き上がり、Read Moreボタンは矢印が右へずれます。

このあたりは `transition` だけで書ける動きですが、動きの速さ（イージング）を全体でそろえておくと、サイト全体に統一感が出る気がします。
このブログでは `cubic-bezier(.2, .7, .2, 1)` をCSS変数に入れて、主な動きで共通にしています（記事中のコードは簡単にするため `ease` と書いています）。

## 5. 技術ブログ向けの小さな動き

あとは、技術ブログでよく見かける細かい部品もいくつか入れています。

### 見出しへのリンク

記事の見出しにカーソルを載せると、左に「#」が出て、押すとアドレスバーがその見出しのURLになって、そのまま共有できます。
リンクから見出しに飛んできたときは、`:target` を使って見出しの背景を薄い緑にふわっと光らせました。

### 画像を押すと拡大

記事の画像を押すと、背景が暗くなって画像が大きく表示されます。
画像の拡大はLightbox系のJavaScriptを入れることが多かったのですが、HTMLの **popover** を使うとJavaScriptなしで開け閉めできます。

```html
<button type="button" popovertarget="zoom-0"><img src="..." alt="..."></button>
<span id="zoom-0" popover>
  <button type="button" popovertarget="zoom-0" popovertargetaction="hide"><img src="..." alt="..."></button>
</span>
```

開くときと閉じるときのアニメーションは、`@starting-style` と `transition-behavior: allow-discrete` を使うとCSSで付けられます。

```css
.zoom-view { transition: opacity .3s, transform .3s, display .3s allow-discrete, overlay .3s allow-discrete; }
.zoom-view:popover-open { opacity: 1; transform: none; }
.zoom-view:not(:popover-open) { opacity: 0; transform: scale(.94); }
@starting-style { .zoom-view:popover-open { opacity: 0; transform: scale(.94); } }
```

ただ、このブログの画像は昔のものが多くてもともと小さいので、拡大してもそこまで大きくはならないです。
大きめの画像であれば、もう少し見栄えがすると思います。

### コードブロックの装飾

コードブロックの右上に言語名（bashなど）を小さく出して、カーソルを載せた行を薄い緑で強調するようにしました。
言語名は `data-lang` 属性に入れて、CSSの `content: attr(data-lang)` で表示する仕組みです。

### 外部リンクの矢印

外部サイトへのリンクの後ろに、小さく薄い「↗」が付きます。
カーソルを載せたときだけ濃くなって、ちょっと右上に動きます。

## 対応ブラウザー

View TransitionsやScroll-driven Animationsは比較的新しい機能なので、ブラウザーによっては動きません。
Chrome、Edge、Safariの新しめのバージョンであればだいたい動くと思います。

最初に決めた方針どおり、未対応のブラウザーでは普通にページが切り替わって普通にスクロールするだけなので、表示が崩れることはありません。

## まとめ

今回取り入れた動きを表にまとめておきます。

| 動き | 使った技術 |
|---|---|
| ページ切り替えのスライド | View Transitions |
| タイトルと画像がつながって動く | View Transitions（`view-transition-name`） |
| 記事や枠がふわっと現れる | Scroll-driven Animations（`view()`） |
| ナビバーが細くなる、読書進捗バー、先頭へ戻るボタン | Scroll-driven Animations（`scroll(root)`） |
| 一覧が時間差で並ぶ | `nth-child` と `animation-delay` |
| 見出しが光る | `:target` |
| カーソルを載せたときの動き | `transition`（イージングはCSS変数で共通化） |
| 画像の拡大 | popover、`@starting-style` |
| コードブロックの言語名 | `data-lang` 属性と `content: attr()` |
| 外部リンクの矢印 | `::after` と `transition` |

どれもCSSだけで書けるので、JavaScriptのライブラリを入れなくてもここまでできるのはだいぶ便利になったなぁと思います。
実際のCSSは[GitHubのリポジトリ](https://github.com/yuuki-arc/yuuki-arc.github.io/tree/develop)の `assets/css/main.css` に全部入っているので、気になったものがあればのぞいてみてください。
