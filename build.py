#!/usr/bin/env python3
"""Générateur du site IvoireFiable.

Lit les fichiers Markdown de content/ et produit le site statique dans docs/
(dossier publié par GitHub Pages).

Usage : python3 build.py
"""
import html
import json
import re
import shutil
from datetime import date
from pathlib import Path

import markdown
import yaml

from annuaire import build_annuaire

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
OUT = ROOT / "docs"
CFG = yaml.safe_load((ROOT / "site.yaml").read_text(encoding="utf-8"))
BASE = CFG["base_path"].rstrip("/")
SITE_URL = CFG["site_url"].rstrip("/")

MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
          "août", "septembre", "octobre", "novembre", "décembre"]


def fr_date(d):
    if isinstance(d, str):
        d = date.fromisoformat(d)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def esc(s):
    return html.escape(str(s), quote=True)


def read_md(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise ValueError(f"En-tête YAML manquant : {path}")
    meta = yaml.safe_load(m.group(1)) or {}
    body = m.group(2)
    meta["slug"] = meta.get("slug") or path.stem
    meta["html"] = markdown.markdown(
        body, extensions=["tables", "toc", "sane_lists", "attr_list"])
    words = len(re.findall(r"\w+", body))
    meta["minutes"] = max(1, round(words / 200))
    return meta


def link(path):
    return f"{BASE}/{path}".replace("//", "/") if path else f"{BASE}/"


def page(title, description, body, canonical_path, extra_head=""):
    full_title = title if title == CFG["name"] else f"{title} | {CFG['name']}"
    canonical = f"{SITE_URL}/{canonical_path}"
    nav = f'<a href="{link("annuaire/")}"><strong>Annuaire</strong></a>' + "".join(
        f'<a href="{link("categorie/" + k + "/")}">{esc(v["name"])}</a>'
        for k, v in CFG["categories"].items())
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:site_name" content="{esc(CFG['name'])}">
<meta property="og:locale" content="fr_FR">
<link rel="stylesheet" href="{link('assets/style.css')}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><circle cx='50' cy='50' r='48' fill='%23f77f00'/><path d='M30 52l14 14 27-30' stroke='white' stroke-width='10' fill='none'/></svg>">
{extra_head}
</head>
<body>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="logo" href="{link('')}"><span class="logo-mark">✓</span><span>Ivoire<strong>Fiable</strong></span></a>
    <nav class="main-nav">{nav}</nav>
  </div>
</header>
<main class="wrap">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p class="footer-tagline">{esc(CFG['tagline'])}</p>
    <p><a href="{link('a-propos/')}">Qui sommes-nous</a> · <a href="{link('methode/')}">Notre méthode</a> · <a href="{link('mentions-legales/')}">Mentions légales</a></p>
    <p class="small">Les informations sont vérifiées à la date indiquée sur chaque guide. Les tarifs et procédures peuvent changer : vérifiez toujours auprès de la source officielle avant d'agir.</p>
  </div>
</footer>
</body>
</html>
"""


def guide_card(g):
    cat = CFG["categories"].get(g["category"], {"name": g["category"]})
    return f"""<article class="card">
  <p class="card-cat">{esc(cat['name'])}</p>
  <h3><a href="{link(g['slug'] + '/')}">{esc(g['title'])}</a></h3>
  <p>{esc(g['description'])}</p>
  <p class="meta">Vérifié le {fr_date(g.get('updated', g['date']))} · {g['minutes']} min de lecture</p>
</article>"""


def write(rel, content):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / ".nojekyll").write_text("")
    shutil.copytree(ROOT / "assets", OUT / "assets")
    if CFG.get("custom_domain"):
        (OUT / "CNAME").write_text(CFG["custom_domain"] + "\n")

    guides = [read_md(p) for p in sorted((CONTENT / "guides").glob("*.md"))]
    guides = [g for g in guides if not g.get("draft")]
    guides.sort(key=lambda g: str(g.get("updated", g["date"])), reverse=True)
    pages = [read_md(p) for p in sorted((CONTENT / "pages").glob("*.md"))]
    urls = [("", date.today().isoformat())]

    # Guides
    for g in guides:
        cat_key = g["category"]
        cat = CFG["categories"][cat_key]
        updated = g.get("updated", g["date"])
        sources = ""
        if g.get("sources"):
            items = "".join(
                f'<li><a href="{esc(s["url"])}" rel="nofollow noopener" target="_blank">{esc(s["title"])}</a></li>'
                for s in g["sources"])
            sources = f'<section class="sources"><h2>Sources consultées</h2><ul>{items}</ul></section>'
        related = [x for x in guides if x["category"] == cat_key and x["slug"] != g["slug"]][:3]
        related_html = ""
        if related:
            related_html = '<section class="related"><h2>À lire aussi</h2><div class="cards">' + \
                "".join(guide_card(x) for x in related) + "</div></section>"
        ld = {
            "@context": "https://schema.org", "@type": "Article",
            "headline": g["title"], "description": g["description"],
            "datePublished": str(g["date"]), "dateModified": str(updated),
            "inLanguage": "fr",
            "author": {"@type": "Organization", "name": CFG["name"]},
            "publisher": {"@type": "Organization", "name": CFG["name"]},
            "mainEntityOfPage": f"{SITE_URL}/{g['slug']}/",
        }
        body = f"""<nav class="crumbs"><a href="{link('')}">Accueil</a> › <a href="{link('categorie/' + cat_key + '/')}">{esc(cat['name'])}</a></nav>
<article class="guide">
  <h1>{esc(g['title'])}</h1>
  <p class="lead">{esc(g['description'])}</p>
  <p class="verified"><span class="badge">✓ Vérifié</span> Informations vérifiées le {fr_date(updated)} · {g['minutes']} min de lecture</p>
  <div class="content">{g['html']}</div>
  {sources}
</article>
{related_html}"""
        write(f"{g['slug']}/index.html", page(
            g["title"], g["description"], body, f"{g['slug']}/",
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'))
        urls.append((f"{g['slug']}/", str(updated)))

    # Annuaire
    urls += build_annuaire({"page": page, "link": link, "write": write, "esc": esc, "cfg": CFG})

    # Pages fixes
    for p in pages:
        body = f'<article class="guide"><h1>{esc(p["title"])}</h1><div class="content">{p["html"]}</div></article>'
        write(f"{p['slug']}/index.html", page(p["title"], p["description"], body, f"{p['slug']}/"))
        urls.append((f"{p['slug']}/", str(p.get("date", date.today()))))

    # Catégories
    for key, cat in CFG["categories"].items():
        items = [g for g in guides if g["category"] == key]
        cards = "".join(guide_card(g) for g in items) or \
            '<p class="empty">Les premiers guides de cette rubrique arrivent très bientôt.</p>'
        body = f"""<nav class="crumbs"><a href="{link('')}">Accueil</a> › {esc(cat['name'])}</nav>
<h1>{esc(cat['name'])}</h1>
<p class="lead">{esc(cat['intro'])}</p>
<div class="cards">{cards}</div>"""
        write(f"categorie/{key}/index.html",
              page(cat["name"], cat["intro"], body, f"categorie/{key}/"))
        urls.append((f"categorie/{key}/", date.today().isoformat()))

    # Accueil
    cats = "".join(
        f'<a class="cat-tile" href="{link("categorie/" + k + "/")}"><strong>{esc(v["name"])}</strong><span>{esc(v["intro"])}</span></a>'
        for k, v in CFG["categories"].items())
    latest = "".join(guide_card(g) for g in guides[:9])
    annuaire_block = ""
    if (OUT / "annuaire" / "index.html").exists():
        annuaire_block = f"""<section class="annuaire-cta">
  <h2>L'annuaire d'Abidjan</h2>
  <p>Restaurants, pharmacies, cliniques, hôtels, banques, garages… Trouvez les bonnes adresses commune par commune, et partagez votre avis.</p>
  <p><a class="btn" href="{link('annuaire/')}">Explorer l'annuaire →</a></p>
</section>"""
    body = f"""<section class="hero">
  <h1>Vos projets en Côte d'Ivoire, <span>sans mauvaise surprise.</span></h1>
  <p>Des guides vérifiés et sourcés pour la diaspora : envoyer de l'argent, acheter un terrain, faire construire, choisir un prestataire de confiance au pays.</p>
  <p class="hero-motto">« {esc(CFG['tagline'])} »</p>
</section>
{annuaire_block}
<section>
  <h2>Nos guides pour la diaspora</h2>
  <div class="cat-grid">{cats}</div>
</section>
<section>
  <h2>Derniers guides</h2>
  <div class="cards">{latest}</div>
</section>
<section class="promise">
  <h2>Pourquoi nous faire confiance ?</h2>
  <ul>
    <li><strong>Chaque guide cite ses sources</strong> : textes officiels, sites des ministères, tarifs publiés par les prestataires.</li>
    <li><strong>Une date de vérification</strong> figure sur chaque page. Les guides sont revus régulièrement.</li>
    <li><strong>Aucun prestataire ne paie pour être bien noté.</strong> Si un lien est commercial, nous le signalons.</li>
  </ul>
  <p><a href="{link('methode/')}">Lire notre méthode →</a></p>
</section>"""
    write("index.html", page(CFG["name"], CFG["description"], body, ""))

    # 404
    write("404.html", page("Page introuvable", "Cette page n'existe pas.",
          f'<h1>Page introuvable</h1><p>Cette page n\'existe pas ou a été déplacée. <a href="{link("")}">Retour à l\'accueil</a>.</p>', "404.html"))

    # sitemap + robots
    sm = "".join(f"<url><loc>{SITE_URL}/{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    print(f"Site généré : {len(guides)} guides, {len(pages)} pages -> {OUT}")


if __name__ == "__main__":
    build()
