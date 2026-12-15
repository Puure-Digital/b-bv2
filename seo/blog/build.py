"""Builds the blog from seo/blog/posts/*.html (this folder is hidden from visitors by .htaccess).
python seo/blog/build.py --preview   builds everything, with a DRAFT ribbon on unconfirmed posts
python seo/blog/build.py             live build: skips any post whose facts are not confirmed
Writes <slug>.html and blog.html at the site root, and keeps the menu, footer, sitemap and old-address redirects in step.
The header, footer, fonts and version numbers are lifted from work.html each time, so pages always match the site."""
import json, re, sys, html, datetime, pathlib
R = pathlib.Path(__file__).resolve().parents[2]; P = R / "seo/blog/posts"; PREVIEW = "--preview" in sys.argv; SITE = "https://beamsandbraces.co.uk/"
rd = lambda f: (R / f).read_text(encoding="utf-8")
def wr(f, s): (R / f).write_text(s, encoding="utf-8", newline="\n")
strip = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s)); esc = lambda s: html.escape(s, quote=True)

def load():
    out = []
    for f in sorted(P.glob("*.html")):
        t = f.read_text(encoding="utf-8"); m = re.match(r"\s*<!--(\{.*?\})-->(.*)", t, re.S); p = json.loads(m.group(1)); p["slug"] = f.stem; p["body"] = m.group(2)
        if "\u2014" in t: sys.exit(f.name + ": contains an em dash")
        if p["confirmed"] or PREVIEW: out.append(p)
        else:
            print("SKIPPED, facts not confirmed:", f.stem); (R / (f.stem + ".html")).unlink(missing_ok=True)
    return sorted(out, key=lambda p: p["date"], reverse=True)
posts = load()
if not posts:
    (R / "blog.html").unlink(missing_ok=True); sys.exit("Nothing to publish")

# 1. menu and footer link on every page (once)
for f in R.glob("*.html"):
    s = f.read_text(encoding="utf-8"); o = s
    if 'class="menu__link" href="blog.html"' not in s:
        s = re.sub(r'(\n\s*)(<li class="menu__item"><a class="menu__link" href="about\.html")', r'\1<li class="menu__item"><a class="menu__link" href="blog.html">Blog</a></li>\1\2', s, count=1)
    if '<li><a href="blog.html">Blog</a></li>' not in s:
        s = re.sub(r'(\n\s*)(<li><a href="about\.html">About</a></li>)', r'\1<li><a href="blog.html">Blog</a></li>\1\2', s, count=1)
    if s != o: f.write_text(s, encoding="utf-8", newline="\n")

# 2. shell, from the live Our Work page
W = rd("work.html"); HEAD0 = W[:W.index("<title>")]
HEAD1 = "  " + W[W.index('<link rel="preload" href="fonts/'):W.index("<main")].replace(' aria-current="page"', ""); FOOT = W[W.index("</main>"):]
LIGHTBOX = re.search(r'<dialog class="lightbox".*?</dialog>', W, re.S).group(0)
CLOSE = re.search(r'<div class="close__actions">.*?<a class="close__phone".*?</a>', W, re.S).group(0)
CSS = """<style>
.post-head{padding-top:var(--sp-12);padding-bottom:var(--sp-12)}
.post-head .page-title{max-width:20ch;font-size:var(--text-h1);text-wrap:balance}.post-head .page-title em{color:var(--color-accent-dark)}
.post-head__lead{margin-top:var(--sp-6);max-width:52ch;font-size:var(--text-body-lg);color:var(--color-muted)}
.post-head__meta{margin-bottom:var(--sp-4);font-size:var(--text-sm);color:var(--color-accent-dark)}
.post-img{margin:0}.post-img img{display:block;width:100%;height:auto}.post-hero img{max-height:78svh;object-fit:cover;object-position:50% 38%}
.post-facts{margin-block:var(--sp-12) 0}.post-body{padding-block:var(--sp-12) var(--section-pad)}
.post-body .prose{margin-inline:auto}.post-body h3{margin-top:var(--sp-6);font-size:var(--text-body-lg);font-weight:600}.post-body .post-img{margin-block:var(--sp-10)}
.feature{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,5fr);gap:var(--gap-md);align-items:center;text-decoration:none}
.feature img{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;object-position:50% 38%}.feature .heading{font-size:var(--text-h2)}
.feature__text{margin-top:var(--sp-5);color:var(--color-muted);max-width:44ch}.feature .link{margin-top:var(--sp-8)}
.post-list{padding-bottom:var(--section-pad)}.post-list .related{margin-top:var(--gap-md)}
.draft{position:fixed;left:0;bottom:0;z-index:999;background:#A1402F;color:#fff;padding:8px 16px;font-size:14px}
@media(max-width:820px){.feature{grid-template-columns:minmax(0,1fr)}}
</style>
"""
def opt(name):
    v = sorted((int(m.group(1)), p.name) for p in (R / "images/opt").glob(name + "-*.webp") if (m := re.fullmatch(re.escape(name) + r"-(\d+)\.webp", p.name)))
    if not v: sys.exit("No optimised photo called " + name)
    return v
def img(name, alt, sizes, first=False):
    v = opt(name); big = v[-1]
    return f'<img src="images/opt/{big[1]}" srcset="{", ".join(f"images/opt/{n} {w}w" for w, n in v)}" sizes="{sizes}" alt="{esc(alt)}" ' + ('fetchpriority="high">' if first else 'loading="lazy" decoding="async">')
def page(slug, title, desc, schema, main, image, draft=False):
    t = esc(title); d = esc(desc); u = SITE + slug; og = SITE + "images/opt/" + opt(image)[-1][1]
    ld = "\n".join('  <script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace("<", "\\u003c") + "</script>" for x in schema)
    robots = "noindex" if draft else "index, follow"
    meta = f'''<title>{t} | Beams &amp; Braces</title>
  <meta name="description" content="{d}" />
  <meta name="robots" content="{robots}" />
  <link rel="canonical" href="{u}" />

  <meta property="og:title" content="{t}">
  <meta property="og:description" content="{d}">
  <meta property="og:type" content="{'website' if slug == 'blog' else 'article'}">
  <meta property="og:url" content="{u}">
  <meta property="og:image" content="{og}">
  <meta property="og:locale" content="en_GB">
  <meta name="twitter:card" content="summary_large_image">

{ld}

'''
    h1 = HEAD1.replace("</head>", CSS + "</head>").replace('class="menu__link" href="blog.html"', 'class="menu__link" href="blog.html" aria-current="page"')
    h1 = re.sub(r"<body[^>]*>", '<body class="page--solid">', h1)
    wr(slug + ".html", HEAD0 + meta + h1 + f'<main id="main-content">\n{main}\n{LIGHTBOX}\n  ' + ('<p class="draft">DRAFT: facts waiting for Darren to confirm</p>' if draft else "") + FOOT)
def crumbs(*c):
    li = "".join(f'<li><a href="{h}">{t}</a></li>' if h else f'<li><span aria-current="page">{t}</span></li>' for t, h in c)
    return f'<nav aria-label="Breadcrumb"><ol class="crumbs crumbs--light">{li}</ol></nav>'
def bc(*c): return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(c)]}
def close(title, text, image): return f'''<section class="close" aria-labelledby="close-heading"><div class="close__media">{img(image, "", "(min-width: 961px) 70vw, 100vw")}</div>
  <div class="close__body wrap"><h2 class="close__title" id="close-heading">{title}</h2><p class="close__text">{text}</p>{CLOSE}</div></section>'''
nice = lambda d: (lambda x: f"{x.day} {x:%B %Y}")(datetime.date.fromisoformat(d))

# 3. posts
for p in posts:
    body = re.sub(r"\{\{photo:([^|]+)\|(\d+)x(\d+)\|([^}]+)\}\}", lambda m: f'<figure class="post-img">{img(m[1], m[4], "(max-width: 760px) 100vw, 70ch")}</figure>', p["body"])
    facts = "".join(f"<div><dd>{a}</dd><dt>{b}</dt></div>" for a, b in p.get("facts", []))
    main = f'''<div class="post-head wrap">{crumbs(("Home", "index.html"), ("Blog", "blog.html"), (p["type"], None))}
  <p class="post-head__meta">{p["type"]}, {nice(p["date"])}</p>
  <h1 class="page-title" id="page-heading">{p["title"]}</h1><p class="post-head__lead">{p["lead"]}</p></div>
<div class="wrap"><figure class="post-img post-hero">{img(p["image"], p["image_alt"], "(min-width: 1320px) 1160px, 100vw", True)}</figure>
  {f'<dl class="facts-row post-facts">{facts}</dl>' if facts else ""}</div>
<div class="post-body wrap"><article class="prose">{body}</article></div>
{close("Picturing something <em>similar?</em>", "Tell me how you'd like to use your garden and we'll plan it from there.", p["image"])}'''
    art = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": strip(p["title"]), "description": p["description"], "datePublished": p["date"], "dateModified": p.get("updated", p["date"]),
           "image": SITE + "images/opt/" + opt(p["image"])[-1][1], "mainEntityOfPage": SITE + p["slug"], "author": {"@type": "Person", "name": "Darren Gooch", "url": SITE + "about"}, "publisher": {"@type": "LocalBusiness", "name": "Beams & Braces", "url": SITE}}
    page(p["slug"], p["seo_title"], p["description"], [art, bc(("Home", ""), ("Blog", "blog"), (strip(p["title"]), p["slug"]))], main, p["image"], not p["confirmed"])
if posts:
    a, rest = posts[0], posts[1:]
    feat = f'''<a class="feature" href="{a["slug"]}.html"><div>{img(a["image"], a["image_alt"], "(max-width: 820px) 100vw, 55vw", True)}</div>
  <div><p class="post-head__meta">{a["type"]}</p><h2 class="heading">{a["title"]}</h2><p class="feature__text">{a["lead"]}</p><span class="link">Read the story</span></div></a>'''
    cards = "".join(f'<li><a href="{p["slug"]}.html"><div class="related__media">{img(p["image"], p["image_alt"], "(max-width: 720px) 100vw, 33vw")}</div><h3 class="related__title">{strip(p["title"])}</h3><p class="related__text">{p["type"]}</p></a></li>' for p in rest)
    d = "Case studies and straight advice on Trex decking from Darren Gooch, TrexPRO Platinum installer in Norwich: real jobs, what went into them and why."
    page("blog", "Trex Decking Case Studies & Advice", d, [{"@context": "https://schema.org", "@type": "Blog", "name": "Beams & Braces blog", "url": SITE + "blog"}, bc(("Home", ""), ("Blog", "blog"))],
         f'''<div class="post-head wrap">{crumbs(("Home", "index.html"), ("Blog", None))}<h1 class="page-title" id="page-heading">Real jobs and straight <em>answers.</em></h1>
  <p class="post-head__lead">What I built, what went into it and why, plus the questions I get asked most about Trex decking.</p></div>
<section class="post-list wrap">{feat}{f'<ul class="related">{cards}</ul>' if cards else ""}</section>
{close("Let's talk about <em>yours.</em>", "Tell me what you're picturing and I'll tell you how I'd build it.", "wa-04")}''', a["image"], not a["confirmed"])

# 4. sitemap, old addresses and the Our Work link: confirmed posts only
live = [p for p in posts if p["confirmed"]]
if live:
    s = rd("sitemap.xml"); s = re.sub(r"\n  <!-- Blog -->.*?<!-- /Blog -->\n", "", s, flags=re.S)
    newest = max(p.get("updated", p["date"]) for p in live)
    u = "".join(f"  <url><loc>{SITE}{x}</loc><lastmod>{m}</lastmod><priority>0.7</priority></url>\n" for x, m in [("blog", newest)] + [(p["slug"], p.get("updated", p["date"])) for p in live])
    wr("sitemap.xml", s.replace("</urlset>", f"\n  <!-- Blog -->\n{u}  <!-- /Blog -->\n</urlset>".lstrip("") ))
    h = rd(".htaccess"); h = re.sub(r"RewriteRule \^blog/\?\$ / \[R=301,L\]\n", "", h)
    for p in live:
        for old in p.get("replaces", []): h = re.sub(rf"(RewriteRule \^{re.escape(old)}/\?\$ )\S+( \[R=301,L\])", rf"\g<1>/{p['slug']}\g<2>", h)
    wr(".htaccess", h)
print("Built", len(posts), "post(s)", "PREVIEW" if PREVIEW else "LIVE")
