"""Génération de l'annuaire IvoireFiable (fiches + pages catégorie × commune).

Lit data/etablissements.json (produit par scripts/import_osm.py) et data/avis.json (avis
modérés). Appelé par build.py.
"""
import json
import math
import re
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).parent

CATS = {
    # clé: (pluriel, singulier, intro)
    "restaurants": ("Restaurants", "Restaurant", "Maquis, restaurants ivoiriens, libanais, européens…"),
    "fast-food": ("Fast-foods", "Fast-food", "Burgers, chawarmas, poulet braisé à emporter."),
    "cafes": ("Cafés", "Café", "Cafés, salons de thé et pâtisseries."),
    "bars": ("Bars et boîtes de nuit", "Bar", "Bars, lounges, maquis-bars et boîtes de nuit."),
    "hotels": ("Hôtels", "Hôtel", "Hôtels, résidences et maisons d'hôtes."),
    "pharmacies": ("Pharmacies", "Pharmacie", "Pharmacies : adresses et contacts."),
    "cliniques": ("Cliniques et hôpitaux", "Clinique / centre de santé", "Cliniques, hôpitaux, centres de santé et cabinets médicaux."),
    "dentistes": ("Dentistes", "Dentiste", "Cabinets et cliniques dentaires."),
    "banques": ("Banques", "Banque", "Agences bancaires."),
    "supermarches": ("Supermarchés", "Supermarché", "Supermarchés et hypermarchés."),
    "boulangeries": ("Boulangeries", "Boulangerie", "Boulangeries et pâtisseries."),
    "coiffeurs": ("Salons de coiffure", "Salon de coiffure", "Coiffeurs, barbiers et salons de tresses."),
    "beaute": ("Instituts de beauté et spas", "Institut de beauté", "Instituts de beauté, onglerie, spas."),
    "garages": ("Garages auto", "Garage", "Garages et réparation automobile."),
    "stations-service": ("Stations-service", "Station-service", "Stations-service."),
    "ecoles": ("Écoles", "École", "Écoles maternelles, primaires et secondaires."),
    "universites": ("Universités et grandes écoles", "Établissement d'enseignement supérieur", "Universités, grandes écoles et instituts."),
    "salles-de-sport": ("Salles de sport", "Salle de sport", "Salles de sport et de fitness."),
    "notaires": ("Notaires", "Notaire", "Études notariales."),
    "avocats": ("Avocats", "Cabinet d'avocats", "Cabinets d'avocats."),
    "agences-immobilieres": ("Agences immobilières", "Agence immobilière", "Agences immobilières."),
    "assurances": ("Assurances", "Assurance", "Compagnies et agences d'assurance."),
    "telephonie": ("Boutiques de téléphonie", "Boutique de téléphonie", "Opérateurs et boutiques de téléphones."),
}

CUISINE = {
    "african": "africaine", "ivorian": "ivoirienne", "regional": "locale", "french": "française",
    "lebanese": "libanaise", "italian": "italienne", "pizza": "pizza", "chinese": "chinoise",
    "japanese": "japonaise", "sushi": "sushi", "indian": "indienne", "asian": "asiatique",
    "burger": "burgers", "chicken": "poulet", "seafood": "fruits de mer", "fish": "poisson",
    "international": "internationale", "grill": "grillades", "barbecue": "grillades",
    "coffee_shop": "café", "ice_cream": "glaces", "sandwich": "sandwichs", "kebab": "chawarma / kebab",
    "senegalese": "sénégalaise", "moroccan": "marocaine", "vietnamese": "vietnamienne",
    "thai": "thaïlandaise", "korean": "coréenne", "mexican": "mexicaine", "steak_house": "grillades",
    "local": "locale", "breakfast": "petit-déjeuner", "pastry": "pâtisserie", "cake": "pâtisserie",
}

DAYS = [("Mo", "lun."), ("Tu", "mar."), ("We", "mer."), ("Th", "jeu."), ("Fr", "ven."),
        ("Sa", "sam."), ("Su", "dim."), ("PH", "jours fériés")]


def slugify(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def human_hours(oh):
    if not oh:
        return ""
    if oh.strip() == "24/7":
        return "Ouvert 24 h/24, 7 j/7"
    s = oh
    for en, fr in DAYS:
        s = re.sub(rf"\b{en}\b", fr, s)
    s = s.replace(" off", " fermé").replace("; ", " · ").replace(",", ", ").replace("-", " – ")
    return s


def dist_km(a, b):
    r = 6371
    p1, p2 = math.radians(a["lat"]), math.radians(b["lat"])
    dp, dl = p2 - p1, math.radians(b["lon"] - a["lon"])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def info_score(it):
    t = it["tags"]
    return sum(bool(t.get(k) or t.get("contact:" + k)) for k in ("phone", "website", "email")) + \
        bool(t.get("opening_hours")) * 2 + bool(t.get("addr:street")) + bool(t.get("cuisine")) + \
        bool(it.get("reviews")) * 3


def build_annuaire(ctx):
    """ctx : dict avec page, link, write, esc, cfg. Retourne la liste (chemin, lastmod) indexables."""
    page, link, write, esc, cfg = ctx["page"], ctx["link"], ctx["write"], ctx["esc"], ctx["cfg"]
    src = ROOT / "data" / "etablissements.json"
    if not src.exists():
        return []
    data = json.loads(src.read_text(encoding="utf-8"))
    items = [i for i in data["items"] if i.get("commune") and i["category"] in CATS]
    reviews_path = ROOT / "data" / "avis.json"
    reviews = json.loads(reviews_path.read_text(encoding="utf-8")) if reviews_path.exists() else []
    by_id = {}
    for r in reviews:
        if r.get("approved"):
            by_id.setdefault(r["id"], []).append(r)
    # Un nom porté par 5 établissements ou plus (« Coiffure dame », « Maquis »…) ne distingue pas
    # la fiche : elle reste en noindex tant qu'elle n'a pas d'avis, pour éviter des centaines de
    # pages indexées sous le même titre.
    name_counts = {}
    for it in items:
        k = slugify(it["name"])
        name_counts[k] = name_counts.get(k, 0) + 1
    for it in items:
        it["reviews"] = by_id.get(it["id"], [])
        it["score"] = info_score(it)
        it["generic"] = name_counts[slugify(it["name"])] >= 5
    imported = data.get("imported", date.today().isoformat())
    d = date.fromisoformat(imported)
    mois = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
            "septembre", "octobre", "novembre", "décembre"]
    imported_fr = f"{d.day} {mois[d.month - 1]} {d.year}"
    avis_endpoint = cfg.get("avis_endpoint", "")
    claim_url = cfg.get("fiche_form_url", "")
    attribution = ('<p class="osm-credit">Données d\'établissements : © '
                   '<a href="https://www.openstreetmap.org/copyright" rel="noopener" target="_blank">'
                   'contributeurs OpenStreetMap</a> (licence ODbL), complétées par IvoireFiable. '
                   'Une erreur ? Signalez-la depuis la fiche.</p>')
    urls = []

    def fr_num(n):
        return f"{n:,}".replace(",", "\u202f")

    # Illustrations originales par catégorie (scripts/illustrations.py) : décoratives, alt vide.
    def icon(cat, size=44):
        return (f'<img class="cat-icon" src="{link("assets/illustrations/" + cat + "-icon.svg")}" '
                f'alt="" width="{size}" height="{size}" loading="lazy">')

    def banner(cat):
        return (f'<div class="cat-banner"><img src="{link("assets/illustrations/" + cat + ".svg")}" '
                f'alt="" width="1200" height="300"></div>')

    def card(it):
        t = it["tags"]
        bits = []
        if t.get("cuisine"):
            bits.append("Cuisine " + ", ".join(CUISINE.get(c.strip(), c.strip()) for c in t["cuisine"].split(";")))
        street = " ".join(x for x in (t.get("addr:housenumber"), t.get("addr:street")) if x)
        if street:
            bits.append(esc(street))
        if t.get("opening_hours"):
            bits.append("Horaires renseignés")
        if t.get("phone") or t.get("contact:phone"):
            bits.append("Téléphone")
        stars = ""
        if it["reviews"]:
            avg = sum(r["note"] for r in it["reviews"]) / len(it["reviews"])
            stars = f'<span class="stars">★ {avg:.1f}/5 · {len(it["reviews"])} avis</span>'
        return (f'<li class="lieu">{icon(it["category"])}<div class="lieu-body"><a href="{link("lieu/" + it["slug"] + "/")}"><strong>{esc(it["name"])}</strong></a>'
                f'{stars}<span class="lieu-meta">{" · ".join(bits) or esc(it["commune"])}</span></div></li>')

    def sort_key(it):
        avg = (sum(r["note"] for r in it["reviews"]) / len(it["reviews"])) if it["reviews"] else 0
        return (-len(it["reviews"]) * avg, -it["score"], it["name"].lower())

    # ---------- Fiches ----------
    for it in items:
        t = it["tags"]
        sing = CATS[it["category"]][1]
        phone = t.get("phone") or t.get("contact:phone")
        web = t.get("website") or t.get("contact:website")
        email = t.get("email") or t.get("contact:email")
        fb = t.get("facebook") or t.get("contact:facebook")
        street = " ".join(x for x in (t.get("addr:housenumber"), t.get("addr:street")) if x)
        rows = []
        rows.append(("Catégorie", f'<a href="{link("annuaire/" + it["category"] + "/" + slugify(it["commune"]) + "/")}">{esc(sing)}</a>'))
        rows.append(("Commune", f'<a href="{link("annuaire/commune/" + slugify(it["commune"]) + "/")}">{esc(it["commune"])}</a>, Abidjan'))
        if street:
            rows.append(("Adresse", esc(street)))
        if t.get("cuisine"):
            rows.append(("Cuisine", esc(", ".join(CUISINE.get(c.strip(), c.strip()) for c in t["cuisine"].split(";")))))
        if t.get("opening_hours"):
            rows.append(("Horaires", esc(human_hours(t["opening_hours"]))))
        if phone:
            p = phone.split(";")[0].strip()
            rows.append(("Téléphone", f'<a href="tel:{esc(p.replace(" ", ""))}">{esc(p)}</a>'))
        if web:
            w = web if web.startswith("http") else "https://" + web
            rows.append(("Site web", f'<a href="{esc(w)}" rel="nofollow noopener" target="_blank">{esc(web)}</a>'))
        if email:
            rows.append(("E-mail", f'<a href="mailto:{esc(email)}">{esc(email)}</a>'))
        if fb:
            rows.append(("Facebook", f'<a href="{esc(fb if fb.startswith("http") else "https://facebook.com/" + fb)}" rel="nofollow noopener" target="_blank">Page Facebook</a>'))
        if t.get("stars"):
            rows.append(("Classement", f'{esc(t["stars"])} étoile(s)'))
        if t.get("payment:mobile_money") == "yes":
            rows.append(("Paiement", "Mobile money accepté"))
        table = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows)
        # Lien simple vers Google Maps : aucune donnée Google n'est récupérée ni stockée.
        # Tant que la fiche a moins de 3 avis IvoireFiable, c'est un bouton ; ensuite, un lien discret.
        gmaps_url = "https://www.google.com/maps/search/?api=1&query=" + quote(f'{it["name"]}, {it["commune"]}, Abidjan')
        own_reviews_enough = len(it["reviews"]) >= 3
        maps = (f'<a class="btn ghost" href="https://www.google.com/maps/dir/?api=1&destination={it["lat"]},{it["lon"]}" target="_blank" rel="noopener">Itinéraire</a>'
                + ("" if own_reviews_enough else
                   f'<a class="btn ghost" href="{esc(gmaps_url)}" target="_blank" rel="noopener nofollow">Voir sur Google Maps</a>'))
        gmaps_small = (f'<p class="small">Voir aussi <a href="{esc(gmaps_url)}" target="_blank" rel="noopener nofollow">{esc(it["name"])} sur Google Maps</a>.</p>'
                       if own_reviews_enough else "")
        avis_btn = ('<a class="btn" href="#donner-avis">✍️ Donner mon avis</a>' if avis_endpoint
                    else '<span class="btn disabled">✍️ Avis bientôt disponibles</span>')
        # --- Bloc avis (résumé + encadré d'appel + formulaire + cartes) ---
        name_e = esc(it["name"])
        avis_form = "" if not avis_endpoint else f"""<section class="avis-cta" id="donner-avis">
  <p class="cta-title">Vous êtes allé chez {name_e} ? Notez votre expérience</p>
  <p class="cta-sub">Touchez une étoile pour commencer : ça prend une minute et aide les autres à choisir.</p>
  <div class="cta-stars" aria-hidden="true">{''.join(f'<button type="button" data-note="{n}" tabindex="-1">★</button>' for n in range(1, 6))}</div>
  <form class="avis-form" data-endpoint="{esc(avis_endpoint)}" data-id="{esc(it['id'])}" data-slug="{esc(it['slug'])}" data-nom="{name_e}">
    <fieldset class="note"><legend>Votre note</legend>
      {''.join(f'<input type="radio" id="n{n}" name="note" value="{n}" required><label for="n{n}" title="{n}/5">★</label>' for n in range(5, 0, -1))}
    </fieldset>
    <label>Votre avis <textarea name="texte" minlength="30" maxlength="2000" rows="5" required placeholder="Accueil, qualité, prix, délais… Racontez votre expérience réelle."></textarea></label>
    <label>Votre prénom (affiché) <input name="prenom" maxlength="40" required></label>
    <label>Quand y êtes-vous allé ? <input name="visite" type="month"></label>
    <label>E-mail (facultatif, jamais publié) <input name="email" type="email" maxlength="120"></label>
    <label class="hp" aria-hidden="true">Ne pas remplir <input name="site" tabindex="-1" autocomplete="off"></label>
    <label class="consent"><input type="checkbox" name="consent" required><span>Je certifie que cet avis décrit une expérience réelle et j'accepte qu'il soit publié avec mon prénom. Les avis sont publiés sans vérification préalable puis contrôlés ; un avis contraire à nos règles peut être retiré (voir les <a href="{link('mentions-legales/')}">mentions légales</a>).</span></label>
    <button class="btn" type="submit">Envoyer mon avis</button>
    <p class="avis-status" role="status"></p>
  </form>
  <button type="button" class="btn cta-open">✍️ Écrire un avis</button>
</section>"""
        revs = it["reviews"]
        if revs:
            avg = sum(r["note"] for r in revs) / len(revs)
            n = len(revs)
            dist = {k: sum(1 for r in revs if int(r["note"]) == k) for k in range(1, 6)}
            bars = "".join(
                f'<div class="bar-row"><span>{k}★</span><span class="bar"><i style="width:{100 * dist[k] / n:.0f}%"></i></span><span>{dist[k]}</span></div>'
                for k in range(5, 0, -1))
            summary = f"""<div class="avis-summary">
  <div class="avg"><strong>{avg:.1f}</strong><span class="stars-big">{"★" * round(avg)}{"☆" * (5 - round(avg))}</span><span>Basé sur {n} avis</span></div>
  <div class="bars">{bars}</div>
</div>"""
            sorter = ("" if n < 2 else
                      '<div class="avis-sort" role="group" aria-label="Trier les avis">Trier : '
                      '<button type="button" data-sort="recent" class="on">Plus récents</button>'
                      '<button type="button" data-sort="haut">Mieux notés</button>'
                      '<button type="button" data-sort="bas">Moins bien notés</button></div>')
            def review_card(r):
                prenom = r.get("prenom") or "Un client"
                hue = sum(map(ord, prenom)) % 360
                note = int(r["note"])
                return (f'<li class="avis-card" data-note="{note}" data-recu="{esc(r.get("recu", ""))}">'
                        f'<div class="avis-head"><span class="avatar" style="background:hsl({hue} 45% 38%)">{esc(prenom[:1].upper())}</span>'
                        f'<span class="who"><strong>{esc(prenom)}</strong><span>{esc(r.get("date", ""))}</span></span>'
                        f'<span class="stars" aria-label="{note} sur 5">{"★" * note}{"☆" * (5 - note)}</span></div>'
                        f'<p>{esc(r["texte"])}</p>'
                        f'<a class="signaler" rel="nofollow" href="mailto:contact@ivoirefiable.com?subject='
                        + quote(f"Signalement d'un avis — {it['name']}") + '&body='
                        + quote(f"Avis de {prenom} ({r.get('date', '')}) sur la fiche https://ivoirefiable.com/lieu/{it['slug']}/\n\nRaison du signalement : ")
                        + '">Signaler</a></li>')
            ordered = sorted(revs, key=lambda r: r.get("recu", ""), reverse=True)
            rev_html = (f'<h2>Avis des clients</h2>{summary}'
                        f'<div class="avis-bar"><h3>{n} avis</h3>{sorter}</div>'
                        f'{avis_form}<ul class="avis-list">{"".join(review_card(r) for r in ordered)}</ul>')
        else:
            rev_html = (f'<h2>Avis des clients</h2><p class="empty">Aucun avis pour le moment. Vous connaissez {name_e} ? '
                        f'Soyez le premier à partager votre expérience.</p>{avis_form}')
        avis_form = ""  # déjà placé dans le bloc avis
        same = [x for x in items if x["category"] == it["category"] and x["id"] != it["id"]]
        near = sorted(same, key=lambda x: dist_km(it, x))[:6]
        near_html = "".join(
            f'<li class="lieu">{icon(x["category"])}<div class="lieu-body"><a href="{link("lieu/" + x["slug"] + "/")}"><strong>{esc(x["name"])}</strong></a>'
            f'<span class="lieu-meta">{esc(x["commune"])} · à {dist_km(it, x):.1f} km</span></div></li>' for x in near)
        claim = (f'<a href="{esc(claim_url.format(name=quote(it["name"]), id=it["id"]))}" target="_blank" rel="noopener">Mettre à jour cette fiche</a>'
                 if claim_url else "")
        desc = f"{sing} à {it['commune']}, Abidjan" + (f" ({street})" if street else "") + \
            " : adresse, " + ("horaires, " if t.get("opening_hours") else "") + \
            ("téléphone, " if phone else "") + "itinéraire et avis clients."
        ld = {"@context": "https://schema.org", "@type": "LocalBusiness", "name": it["name"],
              "address": {"@type": "PostalAddress", "streetAddress": street or None,
                          "addressLocality": it["commune"], "addressRegion": "Abidjan", "addressCountry": "CI"},
              "geo": {"@type": "GeoCoordinates", "latitude": it["lat"], "longitude": it["lon"]}}
        if phone:
            ld["telephone"] = phone.split(";")[0].strip()
        if web:
            ld["url"] = web
        if it["reviews"]:
            ld["aggregateRating"] = {"@type": "AggregateRating", "ratingValue": round(avg, 1),
                                     "reviewCount": len(it["reviews"])}
        indexable = it["score"] >= 2 and (not it["generic"] or bool(it["reviews"]))
        robots = "" if indexable else '<meta name="robots" content="noindex, follow">'
        body = f"""<nav class="crumbs"><a href="{link('')}">Accueil</a> › <a href="{link('annuaire/')}">Annuaire</a> › <a href="{link('annuaire/' + it['category'] + '/')}">{esc(CATS[it['category']][0])}</a> › <a href="{link('annuaire/' + it['category'] + '/' + slugify(it['commune']) + '/')}">{esc(it['commune'])}</a></nav>
<article class="fiche">
  {banner(it['category'])}
  <p class="card-cat">{esc(sing)} · {esc(it['commune'])}</p>
  <h1>{esc(it['name'])}</h1>
  <div class="actions">{avis_btn}{maps}</div>
  <table class="infos">{table}</table>
  <p class="small">Informations mises à jour le {imported_fr}. {claim}</p>
  {rev_html}
  {avis_form}
  {gmaps_small}
  {'<h2>À proximité</h2><ul class="lieux">' + near_html + '</ul>' if near_html else ''}
  {attribution}
</article>"""
        write(f"lieu/{it['slug']}/index.html", page(
            f"{it['name']} – {sing} à {it['commune']}, Abidjan", desc, body, f"lieu/{it['slug']}/",
            robots + f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
            + (f'<script src="{link("assets/avis.js")}" defer></script>' if (avis_endpoint or it["reviews"]) else "")))
        if indexable:
            urls.append((f"lieu/{it['slug']}/", imported))

    communes = sorted({i["commune"] for i in items})

    # ---------- Catégorie × commune ----------
    for cat, (plur, sing, intro) in CATS.items():
        cat_items = [i for i in items if i["category"] == cat]
        if not cat_items:
            continue
        com_links = []
        for com in communes:
            sub = sorted([i for i in cat_items if i["commune"] == com], key=sort_key)
            if not sub:
                continue
            path = f"annuaire/{cat}/{slugify(com)}/"
            com_links.append(f'<li><a href="{link(path)}">{esc(plur)} à {esc(com)}</a> <span class="count">{len(sub)}</span></li>')
            with_hours = sum(1 for i in sub if i["tags"].get("opening_hours"))
            with_phone = sum(1 for i in sub if i["tags"].get("phone") or i["tags"].get("contact:phone"))
            others = "".join(
                f'<a href="{link("annuaire/" + c + "/" + slugify(com) + "/")}">{esc(CATS[c][0])}</a>'
                for c in CATS if c != cat and any(i["category"] == c and i["commune"] == com for i in items))
            body = f"""<nav class="crumbs"><a href="{link('')}">Accueil</a> › <a href="{link('annuaire/')}">Annuaire</a> › <a href="{link('annuaire/' + cat + '/')}">{esc(plur)}</a> › {esc(com)}</nav>
{banner(cat)}
<h1>{esc(plur)} à {esc(com)} (Abidjan)</h1>
<p class="lead">{len(sub)} adresse{'s' if len(sub) > 1 else ''} référencée{'s' if len(sub) > 1 else ''} à {esc(com)} : {with_phone} avec téléphone, {with_hours} avec horaires. Classement par avis clients, puis par informations disponibles.</p>
<ul class="lieux">{''.join(card(i) for i in sub)}</ul>
<section class="related"><h2>Autres catégories à {esc(com)}</h2><p class="chips">{others}</p></section>
{attribution}"""
            desc = f"{len(sub)} {plur.lower()} à {com}, Abidjan : adresses, téléphones, horaires, itinéraires et avis clients. Annuaire IvoireFiable."
            idx = len(sub) >= 3
            write(path + "index.html", page(f"{plur} à {com}, Abidjan : adresses et avis", desc, body, path,
                                            "" if idx else '<meta name="robots" content="noindex, follow">'))
            if idx:
                urls.append((path, imported))
        body = f"""<nav class="crumbs"><a href="{link('')}">Accueil</a> › <a href="{link('annuaire/')}">Annuaire</a> › {esc(plur)}</nav>
{banner(cat)}
<h1>{esc(plur)} à Abidjan</h1>
<p class="lead">{esc(intro)} {len(cat_items)} adresses dans {len(com_links)} communes du Grand Abidjan.</p>
<h2>Par commune</h2><ul class="communes">{''.join(com_links)}</ul>
<h2>Les adresses les plus complètes</h2><ul class="lieux">{''.join(card(i) for i in sorted(cat_items, key=sort_key)[:30])}</ul>
{attribution}"""
        path = f"annuaire/{cat}/"
        write(path + "index.html", page(f"{plur} à Abidjan : toutes les adresses par commune",
                                        f"{len(cat_items)} {plur.lower()} à Abidjan classés par commune : adresses, contacts, horaires et avis.",
                                        body, path))
        urls.append((path, imported))

    # ---------- Pages commune ----------
    for com in communes:
        sub = [i for i in items if i["commune"] == com]
        blocks = "".join(
            f'<li><a href="{link("annuaire/" + c + "/" + slugify(com) + "/")}">{esc(CATS[c][0])}</a> <span class="count">{n}</span></li>'
            for c in CATS for n in [sum(1 for i in sub if i["category"] == c)] if n)
        path = f"annuaire/commune/{slugify(com)}/"
        body = f"""<nav class="crumbs"><a href="{link('')}">Accueil</a> › <a href="{link('annuaire/')}">Annuaire</a> › {esc(com)}</nav>
<h1>{esc(com)} : annuaire des commerces et services</h1>
<p class="lead">{len(sub)} établissements référencés dans la commune de {esc(com)}, à Abidjan.</p>
<ul class="communes">{blocks}</ul>
{attribution}"""
        write(path + "index.html", page(f"{com} (Abidjan) : commerces, restaurants, santé, services",
                                        f"Annuaire de {com}, Abidjan : {len(sub)} restaurants, pharmacies, cliniques, hôtels, banques et services, avec adresses et avis.",
                                        body, path))
        urls.append((path, imported))

    # ---------- Hub ----------
    cat_tiles = "".join(
        f'<a class="cat-tile with-icon" href="{link("annuaire/" + c + "/")}">{icon(c, 52)}<strong>{esc(p)}</strong><span>{fr_num(n)} adresses</span></a>'
        for c, (p, s, i) in CATS.items() for n in [sum(1 for x in items if x["category"] == c)] if n)
    com_list = "".join(f'<li><a href="{link("annuaire/commune/" + slugify(c) + "/")}">{esc(c)}</a></li>' for c in communes)
    body = f"""<nav class="crumbs"><a href="{link('')}">Accueil</a> › Annuaire</nav>
<h1>Annuaire d'Abidjan</h1>
<p class="lead">{fr_num(len(items))} restaurants, pharmacies, cliniques, hôtels et services dans {len(communes)} communes du Grand Abidjan, avec adresses, contacts et avis de vrais clients.</p>
<div class="cat-grid">{cat_tiles}</div>
<h2>Par commune</h2><ul class="communes">{com_list}</ul>
{attribution}"""
    write("annuaire/index.html", page("Annuaire d'Abidjan : restaurants, santé, services par commune",
                                      f"Annuaire de {len(items)} établissements à Abidjan : restaurants, pharmacies, cliniques, hôtels, banques… par commune, avec avis clients.",
                                      body, "annuaire/"))
    urls.append(("annuaire/", imported))
    print(f"Annuaire : {len(items)} fiches, {sum(1 for u in urls if u[0].startswith('lieu/'))} indexables")
    return urls
