// scripts/new_post.py の node 移植（トヨのマシンは python が Windows Store のスタブで動かないため）。処理・テンプレは py と同じ。
// 使い方: node scripts/new_post.mjs --title "ペルソナ" --body draft.txt [--date 2026-09-10] [--desc "..."] [--vol 56] [--dry-run]
//        ハッシュタグ（必須・1記事1〜2つ）: --tag "#SeedsStay" [--tag "#ピアノ"] [--tag-en "#SeedsStay" --tag-en "#Piano"]
//        英語版も一緒に出すとき: --title-en "Persona" --body-en draft_en.txt
//        画像を入れるとき: --image photo.jpg [--image-name letter.jpg]（縮小はしない。幅700pxのJPEGにしてから渡す）
//          本文の入れたい位置に単独行で [img letter.jpg | キャプション | alt文]
//        --root は省略可（既定＝このリポジトリのルート）
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const has = (k) => args.includes(k);
const ROOT = opt("--root") || path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const TITLE = opt("--title");
const BODY = opt("--body");
const DRY = has("--dry-run");
const TITLE_EN = opt("--title-en");
const BODY_EN = opt("--body-en");
if (!!TITLE_EN !== !!BODY_EN) { console.error("--title-en と --body-en は両方を指定してください"); process.exit(1); }
const all = (k) => args.reduce((a, v, i) => (v === k && args[i + 1] ? [...a, args[i + 1]] : a), []);
const TAGS = all("--tag");
const TAGS_EN = all("--tag-en");
if (!TAGS.length) { console.error("--tag は必須です（記事末尾のハッシュタグ。1記事1〜2つ）"); process.exit(1); }
if (TAGS.length > 2) { console.error("タグは1記事1〜2つです"); process.exit(1); }
const TAG_PAIRS = TAGS.map((ja, i) => [ja, TAGS_EN[i] || ja]);
const IMAGE = opt("--image");
const IMAGE_NAME = opt("--image-name", "photo.jpg");
if (IMAGE && !fs.existsSync(IMAGE)) { console.error(`[中止] 画像が見つかりません: ${IMAGE}`); process.exit(1); }
const BASE = "https://www.toyoseeds.com";
const TOP_NEWS_ROWS = 4;
if (!TITLE || !BODY) { console.error("--title --body は必須"); process.exit(1); }

const esc = (t) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const readLF = (p) => { const s = fs.readFileSync(p, "utf8"); return { text: s.replace(/\r\n/g, "\n"), crlf: s.includes("\r\n") }; };
const writeEOL = (p, text, crlf) => fs.writeFileSync(p, crlf ? text.replace(/\n/g, "\r\n") : text, "utf8");

const vols = fs.readdirSync(ROOT).map((n) => /^shachonikki_day(\d+)$/.exec(n)).filter(Boolean).map((m) => +m[1]);
const vol = opt("--vol") ? +opt("--vol") : Math.max(...vols) + 1;
const slug = `shachonikki_day${vol}`;
const prevSlug = `shachonikki_day${vol - 1}`;
if (fs.existsSync(path.join(ROOT, slug)) && !opt("--vol")) { console.error(`[中止] ${slug} はすでに存在します`); process.exit(1); }
if (!fs.existsSync(path.join(ROOT, prevSlug))) { console.error(`[中止] 前の記事 ${prevSlug} が無い`); process.exit(1); }

const dateStr = opt("--date") || new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10); // JST
const iso = dateStr;
const dot = dateStr.replace(/-/g, ".");
const title = TITLE.trim();
// EN切り替え用。属性に入れるのでタグは生かし、& と " だけ逃がす
const attrEn = (v) => v.replace(/&/g, "&amp;").replace(/"/g, "&quot;");
const dataEn = (v, name = "data-en") => (v ? ` ${name}="${attrEn(v)}"` : "");
const titleEn = TITLE_EN ? (/^vol/i.test(TITLE_EN.trim()) ? TITLE_EN.trim() : `vol${vol} ${TITLE_EN.trim()}`) : "";

// 本文: 空行で段落、段落内改行は <br>。裸URLはリンクにする。
// 本文の [表示テキスト](/リンク先/) をリンクにする
const link = (t) => t.replace(/\[([^\]\n]+)\]\((\/[^)\s]*|https?:\/\/[^)\s]+)\)/g,
  (_, label, url) => `<a href="${url}">${label}</a>`);

// PNG / JPEG のヘッダから幅・高さを読む（PIL の代わり）。読めなければ null
function imageSize(p) {
  try {
    const b = fs.readFileSync(p);
    if (b[0] === 0x89 && b.toString("ascii", 1, 4) === "PNG") return [b.readUInt32BE(16), b.readUInt32BE(20)];
    if (b[0] === 0xff && b[1] === 0xd8) {
      for (let i = 2; i + 9 < b.length;) {
        if (b[i] !== 0xff) { i++; continue; }
        const m = b[i + 1];
        if (m >= 0xc0 && m <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(m)) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
        i += 2 + b.readUInt16BE(i + 2);
      }
    }
  } catch {}
  return null;
}
const IMG_RE = /^\[img\s+([^|\]]+?)\s*(?:\|\s*([^|\]]*?)\s*)?(?:\|\s*([^\]]*?)\s*)?\]$/;

const BOX_OPEN = '<div style="margin:34px 0;padding:26px 28px;border-radius:16px;background:var(--soft)">';
// [box] 〜 [/box] の中身を囲みにする。最後の段落は下の余白を詰める
function wrapBox(inner) {
  if (inner.length) inner[inner.length - 1] = inner[inner.length - 1].replace("<p>", '<p style="margin-bottom:0">');
  return BOX_OPEN + "\n" + inner.join("\n\n") + "\n</div>";
}

function buildBody(text) {
  const blocks = [];
  let box = null; // [box] の中を集めている間だけ配列になる
  // [box] / [/box] の行は、前後に空行が無くても段落の区切りとして扱う
  text = text.replace(/\r\n/g, "\n").replace(/^\[(\/?)box\][ \t]*$/gm, "\n[$1box]\n");
  for (const raw of text.trim().split(/\n\s*\n/)) {
    const block = raw.trim();
    if (!block) continue;
    if (block === "[box]") { box = []; continue; }
    if (block === "[/box]") { blocks.push(wrapBox(box || [])); box = null; continue; }
    const im = IMG_RE.exec(block);
    if (im) {
      const name = im[1], caption = (im[2] || "").trim(), alt = (im[3] || "").trim();
      // --dry-run ではまだコピーしていないので、--image で渡された元ファイルから寸法を読む
      const size = imageSize(IMAGE && name === IMAGE_NAME ? IMAGE : path.join(ROOT, slug, name));
      const dims = size ? ` width="${size[0]}" height="${size[1]}"` : "";
      const cap = caption ? `<figcaption>${esc(caption)}</figcaption>` : "";
      (box !== null ? box : blocks).push(`<figure class="wp-block-image size-full"><img src="/${slug}/${name}" alt="${esc(alt || caption)}"${dims} loading="lazy">${cap}</figure>`);
      continue;
    }
    const lines = block.split("\n").map((l) => l.trim()).filter(Boolean).map((l) =>
      // [表示テキスト](/リンク先/) を先にリンクにし、残った裸のURLだけをリンクにする
      link(esc(l)).split(/(<a [^>]*>[\s\S]*?<\/a>)/).map((part, i) =>
        i % 2 ? part : part.replace(/https?:\/\/[^\s<]+/g, (u) => `<a href="${u}" target="_blank" rel="noopener">${u}</a>`)
      ).join("")
    );
    (box !== null ? box : blocks).push("<p>" + lines.join("<br>\n") + "</p>");
  }
  if (box !== null) { console.error("[中止] [box] が [/box] で閉じられていません"); process.exit(1); }
  return blocks.join("\n\n");
}
const plain = (h) => h.replace(/<figure[\s\S]*?<\/figure>/g, "").replace(/<br>\s*/g, " ").replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();

const bodyHtml = buildBody(fs.readFileSync(BODY, "utf8"));
const desc = opt("--desc") || plain(bodyHtml).slice(0, 110) + "…";
const bodyEn = BODY_EN ? buildBody(fs.readFileSync(BODY_EN, "utf8")) : "";
const descEn = bodyEn ? plain(bodyEn).slice(0, 150) + "…" : "";
const prevRead = readLF(path.join(ROOT, prevSlug, "index.html"));
const prevH1 = /<h1([^>]*)>([\s\S]*?)<\/h1>/.exec(prevRead.text);
const prevTitle = prevH1[2].trim();
// 前の記事に英語タイトルがあれば、この記事の「← 前の記事」にも入れる
const prevTitleEn = (/ data-en="([^"]*)"/.exec(prevH1[1]) || [])[1] || "";

const article = `<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title${dataEn(titleEn && titleEn + " | ToyoSeeds LLC")}>vol${vol} ${esc(title)}｜ToyoSeeds合同会社</title>
<meta name="description"${dataEn(descEn, "data-en-content")} content="${esc(desc)}">
<link rel="canonical" href="${BASE}/${slug}/">
<meta property="og:type" content="article">
<meta property="og:title"${dataEn(titleEn && titleEn + " | ToyoSeeds LLC", "data-en-content")} content="vol${vol} ${esc(title)}｜ToyoSeeds合同会社">
<meta property="og:description"${dataEn(descEn, "data-en-content")} content="${esc(desc)}">
<meta property="og:url" content="${BASE}/${slug}/">
<meta property="og:image" content="${BASE}/assets/og-image-v4.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="../assets/content-v2.css">
<script src="../assets/i18n.js" defer></script>
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
</head>
<body>
<header class="content-header">
  <a class="brand" href="/">Toyo<span>Seeds</span></a>
  <nav aria-label="主要メニュー" data-en-aria-label="Main menu">
    <a href="/" data-en="Home">ホーム</a><a href="/news/">News</a><a href="/#company" data-en="Company">会社概要</a><a class="lang-toggle" href="?lang=en" lang="en" data-lang-toggle aria-label="Switch to English">EN</a><a class="nav-contact" href="/contact/" data-en="Contact">お問い合わせ</a>
  </nav>
</header>
<main class="article-shell">
  <a class="back-link" href="/news/" data-en="← Back to News">← News一覧へ</a>
  <article class="article-card">
    <header class="article-title">
      <span class="category" data-en="CEO Diary">社長日記</span>
      <time datetime="${iso}">${dot}</time>
      <h1${dataEn(titleEn)}>vol${vol} ${esc(title)}</h1>
    </header>
    <div class="wp-content"${dataEn(bodyEn)}>${bodyHtml}</div>
    <div class="post-tags" aria-label="ハッシュタグ">${TAG_PAIRS.map(([ja, en]) => `<a href="/tags/#tag-${esc(ja.replace(/^#/, ""))}"${en !== ja ? ` data-en="${esc(en)}"` : ""}>${esc(ja)}</a>`).join("")}</div>
    <div class="post-like">
      <button type="button" class="like-btn" data-slug="${slug}" aria-pressed="false" aria-label="スキ"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5s-7.5-4.6-9.3-9.2C1.4 8 3.3 4.8 6.6 4.5c2-.2 3.7.8 4.6 2.3 1-1.5 2.7-2.5 4.7-2.3 3.3.3 5.2 3.5 3.9 6.8-1.8 4.6-7.8 9.2-7.8 9.2z"/></svg><span data-en="Like">スキ</span></button>
      <span class="like-count" aria-live="polite"></span>
    </div>
  </article>
  <aside class="post-cta">
    <p>ToyoSeeds合同会社は、福岡でAI・データ活用と、宿泊・インバウンドの2つの事業を営んでいます。</p>
    <a href="/#services" data-en="See what ToyoSeeds does →">ToyoSeedsの事業を見る →</a>
  </aside>
  <nav class="article-nav" aria-label="記事の前後移動"><a href="/${prevSlug}/"><small data-en="← Previous">← 前の記事</small><strong${dataEn(prevTitleEn)}>${esc(prevTitle)}</strong></a></nav>
  <a class="button" href="/news/" data-en="All diary entries and news">社長日記・お知らせ一覧へ</a>
</main>
<footer class="content-footer">
  <a class="brand brand--footer" href="/">Toyo<span>Seeds</span></a>
  <div><a href="/privacy-policy/" data-en="Privacy Policy">プライバシーポリシー</a><span>© ToyoSeeds LLC.</span></div>
</footer>
<script defer src="/likes.js"></script>
<script defer src="/_vercel/insights/script.js"></script>
</body>
</html>
`;

const topRow = `      <a class="news-row" href="/${slug}/" style="display:grid;grid-template-columns:130px 110px 1fr;gap:24px;align-items:baseline;padding:22px 8px;border-top:1px solid #DDE1EA;color:#1A2142" style-hover="background:#F7F8FB;color:var(--c-primary)">
        <span style="font-size:15.2px;color:#5A6180;font-variant-numeric:tabular-nums">${dot}</span>
        <span style="font-size:12.9px;font-weight:800;letter-spacing:.1em;color:var(--c-tag-ink);background:var(--c-tag-bg);border-radius:999px;padding:4px 12px;text-align:center" data-en="CEO Diary">社長日記</span>
        <span style="font-size:17.4px;font-weight:600"${dataEn(titleEn)}>vol${vol} ${esc(title)}</span>
      </a>
`;

const changes = [];
function replaceOnce(rel, oldS, newS) {
  const p = path.join(ROOT, rel);
  const { text, crlf } = readLF(p);
  const n = text.split(oldS).length - 1;
  if (n !== 1) { console.error(`[中止] ${rel} に想定箇所が ${n} 件（1件のはず）`); process.exit(1); }
  changes.push(rel);
  if (!DRY) writeEOL(p, text.replace(oldS, newS), crlf);
}

// 0. 画像の取り込み（記事フォルダへコピー）
if (IMAGE) {
  changes.push(`${slug}/${IMAGE_NAME}`);
  if (!DRY) { fs.mkdirSync(path.join(ROOT, slug), { recursive: true }); fs.copyFileSync(IMAGE, path.join(ROOT, slug, IMAGE_NAME)); }
}

// 1. 記事本体（新規ファイルは LF）
changes.push(`${slug}/index.html`);
if (!DRY) { fs.mkdirSync(path.join(ROOT, slug), { recursive: true }); fs.writeFileSync(path.join(ROOT, slug, "index.html"), article, "utf8"); }

// ハッシュタグの台帳（tags/index.html を作る generate_tags_page.mjs が使う）にも足す
changes.push("scripts/tags.json");
if (!DRY) {
  const tagsPath = path.join(ROOT, "scripts", "tags.json");
  const ledger = JSON.parse(fs.readFileSync(tagsPath, "utf8"));
  ledger[slug] = TAG_PAIRS.map(([ja, en]) => ({ ja, en }));
  fs.writeFileSync(tagsPath, JSON.stringify(ledger, null, 2) + "\n", "utf8");
}

// 2. news 一覧の先頭
replaceOnce("news/index.html", '<div class="news-list">',
  `<div class="news-list"><a class="news-list-row" href="/${slug}/"><time datetime="${iso}">${dot}</time><span class="category" data-en="CEO Diary">社長日記</span><strong${dataEn(titleEn)}>vol${vol} ${esc(title)}</strong></a>`);

// 3. トップ News 欄（先頭に足して最古を落とす）
{
  const p = path.join(ROOT, "index.html");
  let { text, crlf } = readLF(p);
  const rowRe = /      <a class="news-row" href="\/[^"]+\/"[\s\S]*?\n      <\/a>\n/g;
  let rows = [...text.matchAll(rowRe)];
  if (!rows.length) { console.error("[中止] トップの News 欄が見つからない"); process.exit(1); }
  text = text.slice(0, rows[0].index) + topRow + text.slice(rows[0].index);
  rows = [...text.matchAll(rowRe)];
  for (const extra of rows.slice(TOP_NEWS_ROWS).reverse()) text = text.slice(0, extra.index) + text.slice(extra.index + extra[0].length);
  changes.push(`index.html（残す${Math.min(rows.length, TOP_NEWS_ROWS)}件／落とす${Math.max(rows.length - TOP_NEWS_ROWS, 0)}件）`);
  if (!DRY) writeEOL(p, text, crlf);
}

// 4. sitemap
replaceOnce("sitemap.xml", "</urlset>", `  <url><loc>${BASE}/${slug}/</loc></url>\n</urlset>`);

// 5. 前の記事に「次の記事 →」
if (prevRead.text.includes("次の記事")) console.log(`[skip] ${prevSlug} には次の記事リンクが既にある`);
else replaceOnce(`${prevSlug}/index.html`, "</a></nav>",
  `</a><a href="/${slug}/"><small data-en="Next →">次の記事 →</small><strong${dataEn(titleEn)}>vol${vol} ${esc(title)}</strong></a></nav>`);

console.log(`vol${vol} ${title}（${dot}）… ${DRY ? "変更予定（--dry-run）" : "更新しました"}`);
for (const c of changes) console.log("  - " + c);
console.log("desc: " + desc);
