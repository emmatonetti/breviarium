"""Appel du moteur Divinum Officium (Perl) en ligne de commande.

Le moteur est un script CGI : il lit ses paramètres dans la variable
d'environnement QUERY_STRING et écrit une page HTML sur sa sortie standard.
Le module CGI de Perl n'étant pas toujours installé, on lui fournit un
remplaçant minimal (dossier engine/perlstub).
"""

from __future__ import annotations

import datetime as dt
import os
import subprocess
from pathlib import Path
from urllib.parse import urlencode

RACINE = Path(__file__).resolve().parent.parent
STUB = RACINE / "engine" / "perlstub"
MOTEUR_PAR_DEFAUT = RACINE / "vendor" / "divinum-officium"

# Rubriques de 1960 (bréviaire de 1962). Autres valeurs possibles :
# "Divino Afflatu - 1954", "Reduced - 1955", "Tridentine - 1570"…
VERSION = "Rubrics 1960 - 1960"


class ErreurMoteur(RuntimeError):
    pass


def dossier_cgi(moteur: Path = MOTEUR_PAR_DEFAUT) -> Path:
    d = moteur / "web" / "cgi-bin" / "horas"
    if not (d / "officium.pl").exists():
        raise ErreurMoteur(
            f"Moteur introuvable dans {moteur}. Lance d'abord scripts/recuperer_moteur.sh"
        )
    return d


def generer(
    date: dt.date,
    commande: str,
    *,
    version: str = VERSION,
    langue2: str = "Francais",
    moteur: Path = MOTEUR_PAR_DEFAUT,
    delai: int = 60,
) -> str:
    """Renvoie le HTML brut produit par le moteur pour une heure d'un jour."""
    params = {
        "date1": date.strftime("%m-%d-%Y"),
        "command": f"pray{commande}",
        "version": version,
        "lang1": "Latin",
        "lang2": langue2,
        "content": "1",
    }
    env = dict(os.environ)
    env["REQUEST_METHOD"] = "GET"
    env["QUERY_STRING"] = urlencode(params)
    proc = subprocess.run(
        ["perl", f"-I{STUB}", "officium.pl"],
        cwd=dossier_cgi(moteur),
        env=env,
        capture_output=True,
        timeout=delai,
    )
    sortie = proc.stdout.decode("utf-8", errors="replace")
    if proc.returncode != 0 or "<TABLE" not in sortie:
        erreur = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
        raise ErreurMoteur(
            f"{date} {commande} : le moteur a échoué (code {proc.returncode}). "
            + (erreur[-1] if erreur else "")
        )
    return sortie
