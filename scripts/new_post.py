#!/usr/bin/env python3
"""社長日記の新規記事を作成し、サイト内の関連箇所をまとめて更新する。

使い方:
    python3 scripts/new_post.py --title "ベクトル" --body draft.txt
    python3 scripts/new_post.py --title "ベクトル" --body draft.txt --date 2026-09-10 --dry-run
    python3 scripts/new_post.py --title "ベクトル" --body draft.txt --image ~/photo.jpg

body ファイルの書き方:
    - 空行で段落を区切る（<p> になる）
    - 段落内の改行はそのまま改行として表示される（<br> になる）
    - リンクは [表示テキスト](/shachonikki_day40/) と書く
    - 囲み（補足やメモ）は [box] と [/box] の行ではさむ
    - 画像を入れたい位置に次の1行を単独で置く:
        [img ファイル名 | キャプション | alt文]
      ファイル名は --image で取り込んだ後の記事内ファイル名（既定 photo.jpg）

更新する箇所（5か所）:
    1. shachonikki_dayNN/index.html  … 記事本体
    2. news/index.html               … 日記・お知らせ一覧の先頭
    3. index.html                    … トップの News 欄（最新4件を維持）
    4. sitemap.xml                   … URL を追加
    5. 1つ前の記事                    … 「次の記事 →」ナビを追加

英語版（EN切り替え）は記事作成と同時に入れられる:
    python3 scripts/new_post.py --title "ベクトル" --body draft.txt \\
        --title-en "Vectors" --body-en draft_en.txt
あとから足すときは:
    python3 scripts/add_translation.py 66 --title "Vectors" --body draft_en.txt
"""
import argparse
import datetime
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.toyoseeds.com"
TOP_NEWS_ROWS = 4  # トップの News 欄に残す件数

ARTICLE = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>vol{vol} {title}｜ToyoSeeds合同会社</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{base}/{slug}/">
<meta property="og:type" content="article">
<meta property="og:title" content="vol{vol} {title}｜ToyoSeeds合同会社">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{base}/{slug}/">
<meta property="og:image" content="{base}/assets/og-image-v4.jpg">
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
      <time datetime="{iso}">{dot}</time>
      <h1>vol{vol} {title}</h1>
    </header>
    <div class="wp-content">{body}</div>
{tags}    <div class="post-like">
      <button type="button" class="like-btn" data-slug="{slug}" aria-pressed="false" aria-label="スキ"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5s-7.5-4.6-9.3-9.2C1.4 8 3.3 4.8 6.6 4.5c2-.2 3.7.8 4.6 2.3 1-1.5 2.7-2.5 4.7-2.3 3.3.3 5.2 3.5 3.9 6.8-1.8 4.6-7.8 9.2-7.8 9.2z"/></svg><span data-en="Like">スキ</span></button>
      <span class="like-count" aria-live="polite"></span>
    </div>
  </article>
  <aside class="post-cta">
    <p data-en="ToyoSeeds LLC runs two businesses out of Fukuoka: AI and data, and places to stay for visitors from overseas.">ToyoSeeds合同会社は、福岡でAI・データ活用と、宿泊・インバウンドの2つの事業を営んでいます。</p>
    <a href="/#services" data-en="See what ToyoSeeds does →">ToyoSeedsの事業を見る →</a>
  </aside>
  <nav class="article-nav" aria-label="記事の前後移動"><a href="/{prev_slug}/"><small data-en="← Previous">← 前の記事</small><strong{prev_title_en}>{prev_title}</strong></a></nav>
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
"""

TOP_ROW = """      <a class="news-row" href="/{slug}/" style="display:grid;grid-template-columns:130px 110px 1fr;gap:24px;align-items:baseline;padding:22px 8px;border-top:1px solid #DDE1EA;color:#1A2142" style-hover="background:#F7F8FB;color:var(--c-primary)">
        <span style="font-size:15.2px;color:#5A6180;font-variant-numeric:tabular-nums">{dot}</span>
        <span style="font-size:12.9px;font-weight:800;letter-spacing:.1em;color:var(--c-tag-ink);background:var(--c-tag-bg);border-radius:999px;padding:4px 12px;text-align:center" data-en="CEO Diary">社長日記</span>
        <span style="font-size:17.4px;font-weight:600">vol{vol} {title}</span>
      </a>
"""


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def latest_vol():
    """既存の shachonikki_dayNN から最大の番号を返す。"""
    nums = [int(m.group(1)) for p in ROOT.glob("shachonikki_day*")
            if (m := re.fullmatch(r"shachonikki_day(\d+)", p.name)) and p.is_dir()]
    return max(nums)


def article_title(slug):
    html = (ROOT / slug / "index.html").read_text(encoding="utf-8")
    return re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S).group(1).strip()


def article_title_en(slug):
    """前の記事に英語タイトル（h1 の data-en）があれば返す。"""
    html = (ROOT / slug / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<h1[^>]*\sdata-en="([^"]*)"', html)
    return m.group(1) if m else ""


def image_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


LINK_RE = re.compile(r"\[([^\]\n]+)\]\((/[^)\s]*|https?://[^)\s]+)\)")


def link(text):
    """本文の [表示テキスト](/リンク先/) をリンクにする。"""
    return LINK_RE.sub(lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', text)


BOX_OPEN = '<div style="margin:34px 0;padding:26px 28px;border-radius:16px;background:var(--soft)">'


def wrap_box(inner):
    """[box] 〜 [/box] の中身を囲みにする。最後の段落は下の余白を詰める。"""
    if inner:
        inner[-1] = inner[-1].replace("<p>", '<p style="margin-bottom:0">', 1)
    return BOX_OPEN + "\n" + "\n\n".join(inner) + "\n</div>"


def build_body(text, slug):
    """本文テキストを wp-content 用の HTML にする。"""
    blocks = []
    box = None  # [box] の中を集めている間だけリストになる
    # [box] / [/box] の行は、前後に空行が無くても段落の区切りとして扱う
    text = re.sub(r"(?m)^\[(/?)box\][ \t]*$", r"\n[\1box]\n", text)
    for raw in re.split(r"\n\s*\n", text.strip()):
        block = raw.strip()
        if not block:
            continue
        if block == "[box]":
            box = []
            continue
        if block == "[/box]":
            blocks.append(wrap_box(box or []))
            box = None
            continue
        m = re.fullmatch(r"\[img\s+([^|\]]+?)\s*(?:\|\s*([^|\]]*?)\s*)?(?:\|\s*([^\]]*?)\s*)?\]", block)
        if m:
            name, caption, alt = m.group(1), (m.group(2) or "").strip(), (m.group(3) or "").strip()
            src = f"/{slug}/{name}"
            size = image_size(ROOT / slug / name)
            dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
            cap = f"<figcaption>{esc(caption)}</figcaption>" if caption else ""
            (box if box is not None else blocks).append(
                f'<figure class="wp-block-image size-full">'
                f'<img src="{src}" alt="{esc(alt or caption)}"{dims} loading="lazy">{cap}</figure>'
            )
            continue
        lines = [link(esc(line.strip())) for line in block.split("\n") if line.strip()]
        (box if box is not None else blocks).append("<p>" + "<br>\n".join(lines) + "</p>")
    if box is not None:
        sys.exit("[中止] [box] が [/box] で閉じられていません")
    return "\n\n".join(blocks)


def plain_text(body_html):
    text = re.sub(r"<figure.*?</figure>", "", body_html, flags=re.S)
    text = re.sub(r"<br>\s*", " ", text)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\s+", " ", text).strip()


def replace_once(path, old, new, changes, dry_run):
    p = ROOT / path
    s = p.read_text(encoding="utf-8")
    if s.count(old) != 1:
        sys.exit(f"[中止] {path} に想定した箇所が {s.count(old)} 件見つかりました（1件のはず）")
    changes.append(path)
    if not dry_run:
        p.write_text(s.replace(old, new, 1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", required=True, help='タイトル（"vol56 " は自動で付く）')
    ap.add_argument("--body", required=True, help="本文テキストファイル")
    ap.add_argument("--date", help="公開日 YYYY-MM-DD（既定: 今日）")
    ap.add_argument("--vol", type=int, help="vol番号（既定: 最新+1）")
    ap.add_argument("--desc", help="meta description（既定: 本文の冒頭から自動生成）")
    ap.add_argument("--image", help="記事に入れる画像ファイル。記事フォルダに取り込む")
    ap.add_argument("--image-name", default="photo.jpg", help="取り込み後のファイル名（既定 photo.jpg）")
    ap.add_argument("--max-width", type=int, default=700, help="画像の最大幅（既定 700px）")
    ap.add_argument("--tag", required=True, action="append",
                    help="記事末尾のハッシュタグ。1記事1〜2つ（2つ付けるなら --tag を2回）")
    ap.add_argument("--tag-en", action="append",
                    help="英語表示のときのハッシュタグ（--tag と同じ順。既定: --tag と同じ）")
    ap.add_argument("--title-en", help="英語のタイトル（EN切り替え用）")
    ap.add_argument("--body-en", help="英訳した本文のテキストファイル（--title-en と一緒に指定）")
    ap.add_argument("--dry-run", action="store_true", help="書き込まずに変更予定だけ表示")
    args = ap.parse_args()

    vol = args.vol or latest_vol() + 1
    slug = f"shachonikki_day{vol}"
    prev_slug = f"shachonikki_day{vol - 1}"
    if (ROOT / slug).exists() and not args.vol:
        sys.exit(f"[中止] {slug} はすでに存在します")
    if not (ROOT / prev_slug).exists():
        sys.exit(f"[中止] 1つ前の記事 {prev_slug} が見つかりません")

    date = datetime.date.fromisoformat(args.date) if args.date else datetime.date.today()
    iso, dot = date.isoformat(), date.strftime("%Y.%m.%d")
    title = args.title.strip()
    changes = []

    # 画像の取り込み（縮小して記事フォルダへ）
    if args.image:
        src = Path(args.image).expanduser()
        if not src.exists():
            sys.exit(f"[中止] 画像が見つかりません: {src}")
        dest = ROOT / slug / args.image_name
        if not args.dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                from PIL import Image
                with Image.open(src) as im:
                    im = im.convert("RGB")
                    im.thumbnail((args.max_width, args.max_width * 8))
                    im.save(dest, quality=82, optimize=True, progressive=True)
            except ImportError:
                shutil.copy(src, dest)
        changes.append(f"{slug}/{args.image_name}")

    body_html = build_body(Path(args.body).read_text(encoding="utf-8"), slug)
    desc = args.desc or (plain_text(body_html)[:110] + "…")

    # 1. 記事本体
    prev_en = article_title_en(prev_slug)
    if len(args.tag) > 2:
        sys.exit("[中止] タグは1記事1〜2つです")
    tags_en = (args.tag_en or []) + args.tag[len(args.tag_en or []):]
    tag_pairs = list(zip(args.tag, tags_en))
    links = ""
    for ja, en in tag_pairs:
        attr = f' data-en="{esc(en)}"' if en != ja else ""
        links += f'<a href="{esc("/tags/#tag-" + ja.lstrip("#"))}"{attr}>{esc(ja)}</a>'
    tags_html = f'    <div class="post-tags" aria-label="ハッシュタグ">{links}</div>\n'
    article = ARTICLE.format(vol=vol, title=esc(title), desc=esc(desc), base=BASE, slug=slug,
                             iso=iso, dot=dot, body=body_html, tags=tags_html, prev_slug=prev_slug,
                             prev_title=esc(article_title(prev_slug)),
                             prev_title_en=f' data-en="{prev_en}"' if prev_en else "")
    changes.append(f"{slug}/index.html")
    if not args.dry_run:
        (ROOT / slug).mkdir(exist_ok=True)
        (ROOT / slug / "index.html").write_text(article, encoding="utf-8")

    # ハッシュタグの台帳（scripts/add_tags.py が使う）にも足す
    changes.append("scripts/tags.json")
    if not args.dry_run:
        tags_path = ROOT / "scripts" / "tags.json"
        ledger = json.loads(tags_path.read_text(encoding="utf-8"))
        ledger[slug] = [{"ja": ja, "en": en} for ja, en in tag_pairs]
        tags_path.write_text(
            json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 2. news 一覧の先頭に追加
    replace_once("news/index.html", '<div class="news-list">',
                 f'<div class="news-list"><a class="news-list-row" href="/{slug}/">'
                 f'<time datetime="{iso}">{dot}</time><span class="category" data-en="CEO Diary">社長日記</span>'
                 f'<strong>vol{vol} {esc(title)}</strong></a>', changes, args.dry_run)

    # 3. トップの News 欄（先頭に追加して古いものを落とす）
    top = ROOT / "index.html"
    s = top.read_text(encoding="utf-8")
    rows = list(re.finditer(r'      <a class="news-row" href="/[^"]+/"[\s\S]*?\n      </a>\n', s))
    if not rows:
        sys.exit("[中止] トップの News 欄が見つかりません")
    s = s[:rows[0].start()] + TOP_ROW.format(slug=slug, dot=dot, vol=vol, title=esc(title)) + s[rows[0].start():]
    rows = list(re.finditer(r'      <a class="news-row" href="/[^"]+/"[\s\S]*?\n      </a>\n', s))
    for extra in reversed(rows[TOP_NEWS_ROWS:]):
        s = s[:extra.start()] + s[extra.end():]
    changes.append("index.html")
    if not args.dry_run:
        top.write_text(s, encoding="utf-8")

    # 4. sitemap
    replace_once("sitemap.xml", "</urlset>",
                 f"  <url><loc>{BASE}/{slug}/</loc></url>\n</urlset>", changes, args.dry_run)

    # 5. 1つ前の記事に「次の記事 →」を足す
    prev_html = (ROOT / prev_slug / "index.html").read_text(encoding="utf-8")
    if "次の記事" in prev_html:
        print(f"[skip] {prev_slug} にはすでに次の記事リンクがあります")
    else:
        replace_once(f"{prev_slug}/index.html", "</a></nav>",
                     f'</a><a href="/{slug}/"><small data-en="Next →">次の記事 →</small>'
                     f'<strong>vol{vol} {esc(title)}</strong></a></nav>', changes, args.dry_run)

    # 英訳（EN切り替え）。両方そろっているときだけ入れる
    if bool(args.title_en) != bool(args.body_en):
        sys.exit("[中止] --title-en と --body-en は両方を指定してください")
    if args.title_en:
        title_en = args.title_en.strip()
        if not title_en.lower().startswith("vol"):
            title_en = f"vol{vol} {title_en}"
        if args.dry_run:
            # 記事ファイルがまだ無いので、英訳の流し込みは走らせられない
            build_body(Path(args.body_en).read_text(encoding="utf-8"), slug)
            changes.append(f'英訳「{title_en}」（--dry-run では流し込みません）')
        else:
            from add_translation import apply_translation
            body_en = build_body(Path(args.body_en).read_text(encoding="utf-8"), slug)
            changes += apply_translation(slug, title_en, body_en, False)

    head = "変更予定（--dry-run なので書き込みません）" if args.dry_run else "更新しました"
    print(f"vol{vol} {title}（{dot}）… {head}")
    for c in changes:
        print(f"  - {c}")
    if not args.dry_run:
        print(f"\n確認: {BASE}/{slug}/")
        print(f"note用テキスト: python3 scripts/export_note.py {vol}")


if __name__ == "__main__":
    main()
