#!/usr/bin/env python3
"""Importe les établissements d'Abidjan depuis OpenStreetMap (API Overpass).

Données © contributeurs OpenStreetMap, licence ODbL (https://www.openstreetmap.org/copyright).
Le site doit afficher cette attribution sur toutes les pages de l'annuaire.

Usage : python3 scripts/import_osm.py                       (API Overpass)
        python3 scripts/import_osm.py --pbf FICHIER.osm.pbf  (extrait local, si Overpass est indisponible)
Produit : data/etablissements.json
Dépendances : pip install requests shapely (+ osmium pour --pbf)
"""
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

import requests
from shapely.geometry import Point, Polygon, MultiPolygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "etablissements.json"
# Serveur principal, puis miroir public si le premier est injoignable.
# On peut forcer un serveur avec la variable d'environnement OVERPASS_URL.
OVERPASS_SERVERS = ([os.environ["OVERPASS_URL"]] if os.environ.get("OVERPASS_URL") else [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
])
HEADERS = {"User-Agent": "IvoireFiable/1.0 (annuaire diaspora; contact via ivoirefiable.com)"}

# Communes du Grand Abidjan (nom affiché -> variantes rencontrées dans OSM)
COMMUNES = {
    "Abobo": ["abobo"], "Adjamé": ["adjame"], "Attécoubé": ["attecoube"],
    "Cocody": ["cocody"], "Koumassi": ["koumassi"], "Marcory": ["marcory"],
    "Plateau": ["plateau", "le plateau"], "Port-Bouët": ["port-bouet", "port bouet"],
    "Treichville": ["treichville"], "Yopougon": ["yopougon"],
    "Bingerville": ["bingerville"], "Songon": ["songon"], "Anyama": ["anyama"],
}

# Catégorie du site -> filtres de tags OSM
CATEGORIES = {
    "restaurants": [("amenity", "restaurant")],
    "fast-food": [("amenity", "fast_food")],
    "cafes": [("amenity", "cafe")],
    "bars": [("amenity", "bar"), ("amenity", "pub"), ("amenity", "nightclub")],
    "hotels": [("tourism", "hotel"), ("tourism", "guest_house"), ("tourism", "motel")],
    "pharmacies": [("amenity", "pharmacy")],
    "cliniques": [("amenity", "clinic"), ("amenity", "hospital"), ("amenity", "doctors")],
    "dentistes": [("amenity", "dentist")],
    "banques": [("amenity", "bank")],
    "supermarches": [("shop", "supermarket")],
    "boulangeries": [("shop", "bakery")],
    "coiffeurs": [("shop", "hairdresser")],
    "beaute": [("shop", "beauty"), ("leisure", "spa")],
    "garages": [("shop", "car_repair")],
    "stations-service": [("amenity", "fuel")],
    "ecoles": [("amenity", "school")],
    "universites": [("amenity", "university"), ("amenity", "college")],
    "salles-de-sport": [("leisure", "fitness_centre")],
    "notaires": [("office", "notary")],
    "avocats": [("office", "lawyer")],
    "agences-immobilieres": [("office", "estate_agent")],
    "assurances": [("office", "insurance")],
    "telephonie": [("shop", "mobile_phone")],
}

KEEP_TAGS = ["phone", "contact:phone", "website", "contact:website", "email", "contact:email",
             "opening_hours", "cuisine", "addr:street", "addr:housenumber", "addr:suburb",
             "addr:city", "stars", "wheelchair", "internet_access", "payment:mobile_money",
             "delivery", "takeaway", "outdoor_seating", "description", "brand", "operator",
             "healthcare:speciality", "isced:level", "facebook", "contact:facebook"]


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", s).strip()


def slugify(s):
    s = norm(s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "sans-nom"


def overpass(query, tries=4):
    """Une seule requête à la fois ; pause croissante en cas de 429/504 ou de coupure réseau."""
    last = None
    for i in range(tries):
        url = OVERPASS_SERVERS[min(i, len(OVERPASS_SERVERS) - 1)]
        try:
            r = requests.post(url, data={"data": query}, headers=HEADERS, timeout=300)
        except requests.RequestException as e:
            last = e
            print(f"{url} injoignable ({type(e).__name__}), essai suivant…", file=sys.stderr)
            continue
        if r.status_code == 200:
            return r.json()
        last = r
        print(f"Overpass {r.status_code} ({url}), nouvel essai dans {30 * (i + 1)} s…", file=sys.stderr)
        time.sleep(30 * (i + 1))
    if isinstance(last, requests.Response):
        last.raise_for_status()
    raise RuntimeError(f"Overpass injoignable : {last}")


def ring_polygons(rel):
    """Construit (grossièrement) le polygone d'une relation à partir de ses membres 'outer'."""
    lines = [[(p["lon"], p["lat"]) for p in m["geometry"]]
             for m in rel.get("members", []) if m.get("role") == "outer" and m.get("geometry")]
    rings, cur = [], []
    pool = lines[:]
    while pool:
        if not cur:
            cur = pool.pop(0)
        joined = False
        for i, ln in enumerate(pool):
            if ln[0] == cur[-1]:
                cur = cur + ln[1:]; pool.pop(i); joined = True; break
            if ln[-1] == cur[-1]:
                cur = cur + ln[::-1][1:]; pool.pop(i); joined = True; break
        if not joined or cur[0] == cur[-1]:
            if len(cur) >= 4:
                rings.append(Polygon(cur))
            cur = []
    if cur and len(cur) >= 4:
        rings.append(Polygon(cur))
    valid = [p.buffer(0) for p in rings]
    return unary_union(valid) if valid else None


def match_commune(raw_name):
    """Nom OSM d'une limite administrative -> nom de commune affiché (ou None)."""
    name = norm(raw_name)
    for display, variants in COMMUNES.items():
        if any(v == name or name.startswith(v) or v in name.split(" ") for v in variants):
            return display
    return None


def add_shape(shapes, display, geom):
    if geom is not None and not geom.is_empty:
        shapes[display] = unary_union([shapes[display], geom]) if display in shapes else geom


# --- Source 1 : API Overpass ------------------------------------------------

DISTRICT_AREA = 'area["name"~"Abidjan"]["boundary"="administrative"]["admin_level"~"^[34]$"]->.d;'


def load_communes():
    # Anyama, Bingerville et Songon sont au niveau 7 dans OSM, les autres communes au niveau 8.
    q = f"""[out:json][timeout:180];
{DISTRICT_AREA}
rel(area.d)["boundary"="administrative"]["admin_level"~"^(7|8|9|10)$"];
out geom;"""
    data = overpass(q)
    shapes = {}
    for rel in data.get("elements", []):
        display = match_commune(rel.get("tags", {}).get("name", ""))
        if display:
            add_shape(shapes, display, ring_polygons(rel))
    return shapes


def collect_overpass():
    shapes = load_communes()
    filters = "".join(
        f'nwr(area.d)["{k}"="{v}"]["name"];' for rules in CATEGORIES.values() for k, v in rules)
    q = f"""[out:json][timeout:300];
{DISTRICT_AREA}
({filters});
out center tags;"""
    elements = []
    for el in overpass(q).get("elements", []):
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        elements.append({"id": f"{el['type'][0]}{el['id']}", "tags": el.get("tags", {}),
                         "lat": lat, "lon": lon})
    return elements, shapes


# --- Source 2 : extrait OSM local (.osm.pbf) --------------------------------
# Secours quand Overpass est indisponible. Extraits : download.geofabrik.de ou
# download.openstreetmap.fr (africa/ivory_coast-latest.osm.pbf). Dépendance : pip install osmium

def collect_pbf(path):
    import osmium
    from shapely import wkb

    wanted = {(k, v) for rules in CATEGORIES.values() for k, v in rules}
    keys = {k for k, _ in wanted}
    factory = osmium.geom.WKBFactory()

    def is_poi(tags):
        return tags.get("name") and any((k, tags.get(k)) in wanted for k in keys)

    class Handler(osmium.SimpleHandler):
        def __init__(self):
            super().__init__()
            self.district, self.shapes, self.elements = None, {}, []

        def node(self, n):
            tags = {t.k: t.v for t in n.tags}
            if is_poi(tags):
                self.elements.append({"id": f"n{n.id}", "tags": tags,
                                      "lat": n.location.lat, "lon": n.location.lon})

        def area(self, a):
            tags = {t.k: t.v for t in a.tags}
            admin = tags.get("boundary") == "administrative"
            poi = is_poi(tags)
            if not (admin or poi):
                return
            try:
                geom = wkb.loads(factory.create_multipolygon(a), hex=True)
            except Exception:
                return
            if admin and tags.get("admin_level") in ("3", "4") and "abidjan" in norm(tags.get("name")):
                self.district = geom
            elif admin and tags.get("admin_level") in ("7", "8", "9", "10"):
                display = match_commune(tags.get("name", ""))
                if display:
                    add_shape(self.shapes, display, geom)
            if poi:
                c = geom.centroid
                kind = "w" if a.from_way() else "r"
                self.elements.append({"id": f"{kind}{a.orig_id()}", "tags": tags,
                                      "lat": c.y, "lon": c.x})

    h = Handler()
    h.apply_file(str(path), locations=True)
    if h.district is None:
        sys.exit("District autonome d'Abidjan introuvable dans l'extrait.")
    district = h.district.buffer(0)
    # Une commune n'est gardée que si elle est dans le District (évite les homonymes ailleurs).
    shapes = {k: v for k, v in h.shapes.items() if district.intersection(v).area > 0.5 * v.area}
    elements = [e for e in h.elements if district.contains(Point(e["lon"], e["lat"]))]
    return elements, shapes


# --- Traitement commun ------------------------------------------------------

def commune_for(lat, lon, tags, shapes):
    pt = Point(lon, lat)
    for name, shape in shapes.items():
        if shape.contains(pt):
            return name
    for key in ("addr:suburb", "addr:city", "addr:district"):
        v = norm(tags.get(key, ""))
        for display, variants in COMMUNES.items():
            if v and any(x in v for x in variants):
                return display
    return None


def main():
    args = sys.argv[1:]
    if args[:1] == ["--pbf"] and len(args) == 2:
        elements, shapes = collect_pbf(Path(args[1]))
        source_note = f"extrait {Path(args[1]).name}"
    elif not args:
        elements, shapes = collect_overpass()
        source_note = "API Overpass"
    else:
        sys.exit("Usage : import_osm.py            (API Overpass)\n"
                 "        import_osm.py --pbf FICHIER.osm.pbf   (extrait local)")
    print(f"Source : {source_note} — communes trouvées ({len(shapes)}) : {sorted(shapes)}", file=sys.stderr)

    items, seen_slugs, seen_ids = [], set(), set()
    for el in elements:
        tags = el["tags"]
        lat, lon = el["lat"], el["lon"]
        if lat is None or not tags.get("name") or el["id"] in seen_ids:
            continue
        cat = next((c for c, rules in CATEGORIES.items()
                    if any(tags.get(k) == v for k, v in rules)), None)
        if not cat:
            continue
        seen_ids.add(el["id"])
        commune = commune_for(lat, lon, tags, shapes)
        base = slugify(f"{tags['name']} {commune or 'abidjan'}")
        slug = base if base not in seen_slugs else f"{base}-{el['id'][1:]}"
        seen_slugs.add(slug)
        items.append({
            "id": el["id"],
            "slug": slug,
            "name": tags["name"].strip(),
            "category": cat,
            "commune": commune,
            "lat": round(lat, 6), "lon": round(lon, 6),
            "tags": {k: tags[k] for k in KEEP_TAGS if k in tags},
        })
    items.sort(key=lambda x: (x["category"], x["commune"] or "~", norm(x["name"]), x["id"]))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({
        "source": "OpenStreetMap (© contributeurs OpenStreetMap, ODbL)",
        "imported": time.strftime("%Y-%m-%d"),
        "items": items}, ensure_ascii=False, indent=1), encoding="utf-8")
    by_cat = {}
    for it in items:
        by_cat[it["category"]] = by_cat.get(it["category"], 0) + 1
    print(f"{len(items)} établissements importés -> {OUT}")
    for c, n in sorted(by_cat.items(), key=lambda x: -x[1]):
        print(f"  {c}: {n}")
    print(f"  sans commune : {sum(1 for i in items if not i['commune'])}")


if __name__ == "__main__":
    main()
