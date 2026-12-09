"""Génère le site statique.

Exemples :
    python -m breviaire.construire                       # 7 jours en arrière, 120 en avant
    python -m breviaire.construire --debut 2026-12-01 --jours 31
    python -m breviaire.construire --heures laudes vepres complies
"""

from __future__ import annotations

import argparse
import datetime as dt
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from . import moteur
from .analyse import analyser
from .heures import HEURES, PAR_SLUG
from .rendu import RACINE, Jour, Rendu


def _date(texte: str) -> dt.date:
    return dt.date.fromisoformat(texte)


def arguments(argv=None):
    p = argparse.ArgumentParser(description="Génère le site du bréviaire romain (rubriques de 1960).")
    p.add_argument("--debut", type=_date, default=None,
                   help="premier jour (AAAA-MM-JJ). Par défaut : il y a 7 jours.")
    p.add_argument("--jours", type=int, default=128, help="nombre de jours à générer (défaut : 128).")
    p.add_argument("--heures", nargs="+", choices=[h.slug for h in HEURES], default=[h.slug for h in HEURES],
                   help="heures à générer (défaut : toutes).")
    p.add_argument("--sortie", type=Path, default=RACINE / "site", help="dossier de sortie (défaut : site/).")
    p.add_argument("--moteur", type=Path, default=moteur.MOTEUR_PAR_DEFAUT,
                   help="dossier du dépôt Divinum Officium (défaut : vendor/divinum-officium).")
    p.add_argument("--version", default=moteur.VERSION, help=f"version des rubriques (défaut : {moteur.VERSION}).")
    p.add_argument("--sans-traduction", action="store_true", help="latin seul, sans la traduction française.")
    p.add_argument("--titre", default="Bréviaire romain", help="nom du site.")
    p.add_argument("--base", default="", help="chemin du site sur le serveur, ex. /breviarium (pour la page 404).")
    p.add_argument("--taches", type=int, default=4, help="nombre d'appels au moteur en parallèle.")
    return p.parse_args(argv)


def construire(args) -> int:
    debut = args.debut or (dt.date.today() - dt.timedelta(days=7))
    dates = [debut + dt.timedelta(days=i) for i in range(args.jours)]
    ensemble = set(dates)
    heures = [PAR_SLUG[s] for s in args.heures if s in PAR_SLUG]
    heures.sort(key=HEURES.index)
    sortie: Path = args.sortie
    rendu = Rendu(args.titre, traduction=not args.sans_traduction)

    if sortie.exists():
        shutil.rmtree(sortie)
    sortie.mkdir(parents=True)
    shutil.copytree(RACINE / "statique", sortie / "statique")
    (sortie / ".nojekyll").write_text("")  # GitHub Pages : servir les fichiers tels quels

    taches = [(d, h) for d in dates for h in heures]
    print(f"{len(dates)} jours × {len(heures)} heures = {len(taches)} pages, du {dates[0]} au {dates[-1]}")
    erreurs: list[str] = []
    entetes: dict[dt.date, Jour] = {}
    t0 = time.time()

    def une_page(d: dt.date, h):
        brut = moteur.generer(d, h.commande, version=args.version, moteur=args.moteur)
        office = analyser(brut)
        html = rendu.office(office, d, h, ensemble)
        dossier = sortie / d.isoformat()
        dossier.mkdir(exist_ok=True)
        (dossier / f"{h.slug}.html").write_text(html, encoding="utf-8")
        return d, h, office

    with ThreadPoolExecutor(max_workers=max(1, args.taches)) as pool:
        futurs = [pool.submit(une_page, d, h) for d, h in taches]
        for n, f in enumerate(as_completed(futurs), 1):
            try:
                d, h, office = f.result()
            except Exception as e:  # on continue : une page manquante n'empêche pas le reste
                erreurs.append(str(e))
                continue
            # Le nom du jour est pris dans les Laudes (ou à défaut la première heure générée) :
            # aux Vêpres du samedi, l'en-tête annonce déjà le dimanche.
            if h.slug == "laudes" or d not in entetes:
                entetes[d] = Jour(d, office.jour, office.rang, office.couleur, office.notes)
            if n % 50 == 0 or n == len(futurs):
                print(f"  {n}/{len(futurs)} pages ({time.time() - t0:.0f} s)", flush=True)

    jours = [entetes[d] for d in dates if d in entetes]
    for j in jours:
        (sortie / j.iso / "index.html").write_text(rendu.jour(j, ensemble), encoding="utf-8")
    (sortie / "index.html").write_text(rendu.accueil(jours), encoding="utf-8")
    (sortie / "404.html").write_text(rendu.introuvable(jours, args.base), encoding="utf-8")

    print(f"Site généré dans {sortie} en {time.time() - t0:.0f} s.")
    if erreurs:
        print(f"{len(erreurs)} page(s) en erreur :", file=sys.stderr)
        for e in erreurs[:20]:
            print("  " + e, file=sys.stderr)
        return 1
    return 0


def main(argv=None):
    sys.exit(construire(arguments(argv)))


if __name__ == "__main__":
    main()
