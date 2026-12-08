#!/usr/bin/env python3
"""Importe les établissements d'Abidjan depuis OpenStreetMap (API Overpass).

Données © contributeurs OpenStreetMap, licence ODbL (https://www.openstreetmap.org/copyright).
Le site doit afficher cette attribution sur toutes les pages de l'annuaire.

Usage : python3 scripts/import_osm.py
Produit : data/etablissements.json
Dépendances : pip install requests shapely
"""
import json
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
OVERPASS = "https://overpass-api.de/api/interpreter"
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
    for i in range(tries):
        r = requests.post(OVERPASS, data={"data": query}, headers=HEADERS, timeout=300)
        if r.status_code == 200:
            return r.json()
        print(f"Overpass {r.status_code}, nouvel essai dans {30 * (i + 1)} s…", file=sys.stderr)
        time.sleep(30 * (i + 1))
    r.raise_for_status()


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


def load_communes():
    q = """[out:json][timeout:180];
area["name"~"Abidjan"]["boundary"="administrative"]["admin_level"~"^[34]$"]->.d;
rel(area.d)["boundary"="administrative"]["admin_level"~"^(8|9|10)$"];
out geom;"""
    data = overpass(q)
    shapes = {}
    for rel in data.get("elements", []):
        name = norm(rel.get("tags", {}).get("name", ""))
        for display, variants in COMMUNES.items():
            if any(v == name or name.startswith(v) or v in name.split(" ") for v in variants):
                geom = ring_polygons(rel)
                if geom is not None and not geom.is_empty:
                    shapes[display] = unary_union([shapes[display], geom]) if display in shapes else geom
    print(f"Communes trouvées : {sorted(shapes)}", file=sys.stderr)
    return shapes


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
    shapes = load_communes()
    filters = "".join(
        f'nwr(area.d)["{k}"="{v}"]["name"];' for rules in CATEGORIES.values() for k, v in rules)
    q = f"""[out:json][timeout:300];
area["name"~"Abidjan"]["boundary"="administrative"]["admin_level"~"^[34]$"]->.d;
({filters});
out center tags;"""
    data = overpass(q)
    items, seen_slugs = [], set()
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if lat is None or not tags.get("name"):
            continue
        cat = next((c for c, rules in CATEGORIES.items()
                    if any(tags.get(k) == v for k, v in rules)), None)
        if not cat:
            continue
        commune = commune_for(lat, lon, tags, shapes)
        base = slugify(f"{tags['name']} {commune or 'abidjan'}")
        slug = base if base not in seen_slugs else f"{base}-{el['id']}"
        seen_slugs.add(slug)
        items.append({
            "id": f"{el['type'][0]}{el['id']}",
            "slug": slug,
            "name": tags["name"].strip(),
            "category": cat,
            "commune": commune,
            "lat": round(lat, 6), "lon": round(lon, 6),
            "tags": {k: tags[k] for k in KEEP_TAGS if k in tags},
        })
    items.sort(key=lambda x: (x["category"], x["commune"] or "~", norm(x["name"])))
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
