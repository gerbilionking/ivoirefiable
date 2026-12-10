#!/usr/bin/env python3
"""Récupère les avis APPROUVÉS depuis le service de réception (Google Apps Script)
et les écrit dans data/avis.json, lu par build.py.

Usage : python3 scripts/import_avis.py   (puis python3 build.py)
L'URL du service est lue dans site.yaml → avis_endpoint.
Seuls les avis cochés « Approuvé » dans la feuille de modération sont renvoyés ;
les e-mails ne sont jamais transmis.
"""
import json
import sys
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "avis.json"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]


def mois_fr(iso):
    """'2026-12' ou '2026-12-10' -> 'décembre 2026' ; '' si illisible."""
    try:
        y, m = iso.split("-")[:2]
        return f"{MOIS[int(m) - 1]} {int(y)}"
    except (ValueError, IndexError, AttributeError):
        return ""


def main():
    cfg = yaml.safe_load((ROOT / "site.yaml").read_text(encoding="utf-8"))
    url = cfg.get("avis_endpoint")
    if not url:
        sys.exit("avis_endpoint vide dans site.yaml : rien à importer.")
    r = requests.get(url, timeout=60, allow_redirects=True)
    r.raise_for_status()
    rows = r.json()

    known = {i["id"] for i in json.loads(
        (ROOT / "data" / "etablissements.json").read_text(encoding="utf-8"))["items"]}
    avis = []
    for x in rows:
        if not x.get("approved") or x.get("id") not in known:
            continue
        note = int(x.get("note", 0))
        if not 1 <= note <= 5 or not x.get("texte"):
            continue
        visite = mois_fr(x.get("visite", ""))
        avis.append({
            "id": x["id"],
            "note": note,
            "prenom": str(x.get("prenom", "")).strip()[:40] or "Un client",
            "texte": str(x["texte"]).strip(),
            "date": ("visite en " + visite) if visite else mois_fr(x.get("recu", "")),
            "recu": str(x.get("recu", ""))[:10],
            "approved": True,
        })
    OUT.write_text(json.dumps(avis, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(avis)} avis approuvés -> {OUT}")


if __name__ == "__main__":
    main()
