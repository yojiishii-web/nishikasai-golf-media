#!/usr/bin/env python3
"""西葛西ゴルフ帖 — 静的サイト生成スクリプト

使い方:  python3 build.py        → dist/ にサイト一式を出力
記事:    content/articles/<slug>.md（先頭に --- で囲んだ項目）
施設:    data/facilities.json
記事中で使える短縮記法:
  {{facility:slug}}  … 施設カードを差し込む
  {{cta}}            … 運営店舗の体験予約ボックス
  {{compare}}        … 全施設の比較表
"""
import html, json, os, re, shutil, sys
from datetime import date
from pathlib import Path

import markdown

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
if os.environ.get("SITE_URL"):
    CFG["site_url"] = os.environ["SITE_URL"]
BASE = CFG["site_url"].rstrip("/")
FAC = json.loads((ROOT / "data/facilities.json").read_text(encoding="utf-8"))
FAC_BY = {f["slug"]: f for f in FAC}
e = lambda s: html.escape(str(s), quote=True)


# ---------- 記事の読み込み ----------
def parse(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not m:
        sys.exit(f"先頭の --- 項目がありません: {path}")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"')
    for req in ("title", "date", "description"):
        if not meta.get(req):
            sys.exit(f"{path.name}: {req} がありません")
    meta["slug"] = path.stem
    meta["tags"] = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
    meta["draft"] = meta.get("draft", "false").lower() == "true"
    meta["body"] = m.group(2)
    return meta


def load_articles():
    arts = [parse(p) for p in sorted((ROOT / "content/articles").glob("*.md"))]
    arts = [a for a in arts if not a["draft"]]
    return sorted(arts, key=lambda a: a["date"], reverse=True)


# ---------- 部品 ----------
def badge_self(f):
    return f'<a class="tag self" href="{BASE}/about/" title="当サイトの運営元です">運営元</a>' if f.get("self") else ""


def fac_card(f):
    pts = "".join(f"<li>{e(p)}</li>" for p in f.get("points", []))
    link = f'<a class="btn sm" href="{e(f["cta_url"])}">体験を予約する</a>' if f.get("cta_url") else ""
    return f'''<div class="fcard{' me' if f.get('self') else ''}">
<div class="fhd"><a href="{BASE}/facilities/{f['slug']}/"><b>{e(f['name'])}</b></a>{badge_self(f)}<span class="tag">{e(f['type'])}</span></div>
<dl><dt>料金の目安</dt><dd>{e(f['price'])}</dd><dt>アクセス</dt><dd>{e(f['access'])}</dd><dt>向いている人</dt><dd>{e(f['who'])}</dd></dl>
<ul>{pts}</ul>{link}</div>'''


def compare_table():
    rows = "".join(
        f'<tr class="{"me" if f.get("self") else ""}"><td><a href="{BASE}/facilities/{f["slug"]}/"><b>{e(f["name"])}</b></a>{badge_self(f)}</td>'
        f'<td>{e(f["type"])}</td><td class="num">{e(f["price"])}</td><td>{e(f["access"])}</td><td>{e(f["who"])}</td></tr>'
        for f in FAC)
    return ('<div class="scroll"><table class="tbl stack"><thead><tr><th>施設</th><th>タイプ</th><th>料金の目安</th><th>アクセス</th>'
            f'<th>向いている人</th></tr></thead><tbody>{rows}</tbody></table></div>'
            '<p class="note">PR｜「運営元」の表示がある施設は当サイトの運営元です。料金は税込の目安です。公開情報を編集部が確認したもので、改定やキャンペーンで変わります。必ず各施設の公式サイトでご確認ください。</p>')


def cta_box():
    return f'''<div class="ctabox"><div><b>西葛西駅 徒歩1分・24時間営業のインドアゴルフ</b>
<p>当サイト運営元の「{e(CFG['operator'])}」では、体験レッスンを受け付けています。</p></div>
<a class="btn" href="{e(CFG['trial_url'])}">体験レッスンを見る</a></div>'''


def shortcodes(htmltext):
    htmltext = re.sub(r'href="/(?!/)', f'href="{BASE}/', htmltext)
    htmltext = re.sub(r"(<p>)?\{\{facility:([\w-]+)\}\}(</p>)?",
                      lambda m: fac_card(FAC_BY[m.group(2)]) if m.group(2) in FAC_BY else "", htmltext)
    htmltext = re.sub(r"(<p>)?\{\{cta\}\}(</p>)?", lambda m: cta_box(), htmltext)
    htmltext = re.sub(r"(<p>)?\{\{compare\}\}(</p>)?", lambda m: compare_table(), htmltext)
    return htmltext


# ---------- ページの枠 ----------
def page(title, desc, body, path, jsonld=None, extra_head=""):
    canonical = f"{BASE}{path}"
    full_title = title if title == CFG["site_name"] else f"{title}｜{CFG['site_name']}"
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    return f'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(full_title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canonical)}"><meta property="og:title" content="{e(full_title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="{e(canonical)}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Zen+Kaku+Gothic+New:wght@500;700;900&family=Noto+Sans+JP:wght@400;500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{BASE}/static/style.css">{ld}{extra_head}</head><body>
<header><div class="wrap hdr"><a class="logo" href="{BASE}/"><svg width="20" height="24" viewBox="0 0 22 26" aria-hidden="true"><path d="M4 1v24" stroke="currentColor" stroke-width="2.4"/><path d="M5 2l14 5-14 5z" fill="#e2402b"/></svg>{e(CFG['site_name'])}</a>
<nav><a href="{BASE}/articles/">記事一覧</a><a href="{BASE}/facilities/">施設を比較</a><a href="{BASE}/#shindan">3問診断</a><a href="{BASE}/about/">運営者情報</a></nav></div></header>
<main>{body}</main>
<footer class="band"><div class="wrap fgrid">
<div><b class="fname">{e(CFG['site_name'])}</b><p>{e(CFG['tagline'])}</p><p class="note">{e(CFG['disclosure'])}</p></div>
<div><b>サイト情報</b><p><a href="{BASE}/about/">運営者情報・掲載方針</a><br><a href="{BASE}/privacy/">プライバシーポリシー</a><br><a href="{BASE}/articles/">記事一覧</a><br><a href="{BASE}/facilities/">施設一覧</a></p></div>
</div><p class="copy">© {date.today().year} {e(CFG['site_name'])}（運営：{e(CFG['operator'])}）</p></footer>
<script src="{BASE}/static/app.js" defer></script></body></html>'''


def write(path, content):
    out = DIST / path.lstrip("/") / "index.html" if path.endswith("/") else DIST / path.lstrip("/")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")


def art_item(a):
    tags = "".join(f'<span class="tag">{e(t)}</span>' for t in a["tags"][:3])
    return f'''<a class="aitem" href="{BASE}/articles/{a['slug']}/"><span class="adate">{e(a['date'])}</span>
<b><span class="prs">PR</span>{e(a['title'])}</b><span class="adesc">{e(a['description'])}</span><span>{tags}</span></a>'''


# ---------- 各ページ ----------
def build():
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "static", DIST / "static")
    arts = load_articles()
    md = markdown.Markdown(extensions=["tables", "toc", "attr_list"])
    urls = ["/", "/articles/", "/facilities/", "/about/", "/privacy/"]

    # 記事
    for i, a in enumerate(arts):
        md.reset()
        body = shortcodes(md.convert(a["body"]))
        toc = md.toc if "<li>" in md.toc else ""
        related = "".join(art_item(x) for x in [x for x in arts if x is not a][:3])
        updated = f'<span>更新 {e(a["updated"])}</span>' if a.get("updated") else ""
        content = f'''<article class="band"><div class="wrap narrow">
<p class="crumb"><a href="{BASE}/">トップ</a> › <a href="{BASE}/articles/">記事一覧</a></p>
<h1><a class="prb" href="{BASE}/about/#pr" title="広告を含む記事です">PR</a>{e(a['title'])}</h1><p class="meta"><span>公開 {e(a['date'])}</span>{updated}<span>文：{e(a.get('author','西葛西ゴルフ帖 編集部'))}</span><a href="{BASE}/about/#pr">広告表記について</a></p>
{f'<nav class="toc"><b>目次</b>{toc}</nav>' if toc else ''}
<div class="prose">{body}</div>
{cta_box()}
<h2 class="rel">あわせて読みたい</h2><div class="alist">{related}</div></div></article>'''
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "datePublished": a["date"],
              "dateModified": a.get("updated", a["date"]), "description": a["description"],
              "author": {"@type": "Organization", "name": CFG["site_name"]},
              "publisher": {"@type": "Organization", "name": CFG["operator"]}}
        write(f"/articles/{a['slug']}/", page(a["title"], a["description"], content, f"/articles/{a['slug']}/", ld))
        urls.append(f"/articles/{a['slug']}/")

    # 記事一覧
    write("/articles/", page("記事一覧", "西葛西・葛西エリアのインドアゴルフに関する記事一覧。",
          f'<section class="band"><div class="wrap"><h1>記事一覧</h1><div class="alist">{"".join(art_item(a) for a in arts)}</div></div></section>', "/articles/"))

    # 施設
    for f in FAC:
        pts = "".join(f"<li>{e(p)}</li>" for p in f.get("points", []))
        rows = [("タイプ", f["type"]), ("料金の目安", f["price"]), ("アクセス", f["access"])]
        if f.get("address"): rows.append(("住所", f["address"]))
        if f.get("hours"): rows.append(("営業時間", f["hours"]))
        rows += [("向いている人", f["who"]), ("情報の出典", f"{f.get('source','')}（{f.get('checked','')}確認）")]
        dl = "".join(f"<tr><th>{e(k)}</th><td>{e(v)}</td></tr>" for k, v in rows)
        off = f'<p><a href="{e(f["url"])}" rel="nofollow">公式サイトを見る</a></p>' if f.get("url") else ""
        mention = [a for a in arts if f["slug"] in a["body"]][:3]
        content = f'''<section class="band"><div class="wrap narrow"><p class="crumb"><a href="{BASE}/">トップ</a> › <a href="{BASE}/facilities/">施設一覧</a></p>
<h1>{e(f['name'])}</h1>{badge_self(f)}<p class="lead">{e(f['why'])}</p>
<table class="spec">{dl}</table><h2>ここがポイント</h2><ul class="prose">{pts}</ul>{off}
{cta_box() if f.get('self') else ''}
{('<h2 class="rel">この施設が登場する記事</h2><div class="alist">' + ''.join(art_item(a) for a in mention) + '</div>') if mention else ''}
<p class="note">料金・営業時間は変更される場合があります。最新情報は公式サイトでご確認ください。</p></div></section>'''
        write(f"/facilities/{f['slug']}/", page(f"{f['name']}の料金・特徴", f"{f['name']}の料金の目安、アクセス、向いている人を紹介。", content, f"/facilities/{f['slug']}/"))
        urls.append(f"/facilities/{f['slug']}/")
    write("/facilities/", page("西葛西・葛西のインドアゴルフ施設一覧", "西葛西・葛西エリアのインドアゴルフ・ゴルフスクールの料金と特徴を一覧で比較。",
          f'<section class="band"><div class="wrap"><h1>施設を比較する</h1>{compare_table()}<div class="fgrid2">{"".join(fac_card(f) for f in FAC)}</div></div></section>', "/facilities/"))

    # トップ
    fjson = json.dumps([{k: f.get(k) for k in ("slug", "name", "self", "type", "price", "tags", "why", "access", "who", "features", "checked", "points", "join", "trial", "hours", "cta_url")} for f in FAC], ensure_ascii=False)
    top = (ROOT / "templates/home.html").read_text(encoding="utf-8")
    top = (top.replace("{{BASE}}", BASE).replace("{{LATEST}}", "".join(art_item(a) for a in arts[:6]))
              .replace("{{COMPARE}}", compare_table()).replace("{{FAC_JSON}}", fjson.replace("</", "<\\/"))
              .replace("{{TRIAL}}", e(CFG["trial_url"])))
    write("/", page(CFG["site_name"], "西葛西・葛西のインドアゴルフ・ゴルフスクールを目的・時間帯・予算で比較。3問診断、料金比較表、選び方ガイド。", top, "/",
          {"@context": "https://schema.org", "@type": "WebSite", "name": CFG["site_name"], "url": BASE + "/"}))

    # 固定ページ
    for slug, title in (("about", "運営者情報・掲載方針"), ("privacy", "プライバシーポリシー")):
        md.reset()
        body = md.convert((ROOT / f"content/pages/{slug}.md").read_text(encoding="utf-8"))
        for k, v in CFG.items():
            body = body.replace("{{" + k + "}}", e(v))
        write(f"/{slug}/", page(title, title, f'<section class="band"><div class="wrap narrow"><h1>{title}</h1><div class="prose">{body}</div></div></section>', f"/{slug}/"))

    write("/404.html", page("ページが見つかりません", "", f'<section class="band"><div class="wrap narrow"><h1>ページが見つかりません</h1><p><a href="{BASE}/">トップへ戻る</a></p></div></section>', "/404.html"))
    sm = "".join(f"<url><loc>{e(BASE + u)}</loc></url>" for u in urls)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>', encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    if CFG.get("domain"):
        (DIST / "CNAME").write_text(CFG["domain"], encoding="utf-8")
    print(f"OK: 記事{len(arts)}本・施設{len(FAC)}件 → {DIST}")


if __name__ == "__main__":
    build()
