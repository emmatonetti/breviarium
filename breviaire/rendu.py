"""Mise en page HTML des offices, des jours et de l'accueil (gabarits Jinja2)."""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .analyse import Office
from .heures import HEURES, Heure

RACINE = Path(__file__).resolve().parent.parent

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]
JOURS_COURTS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
MOIS_COURTS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.",
               "août", "sept.", "oct.", "nov.", "déc."]


def date_longue(d: dt.date) -> str:
    jour = "1er" if d.day == 1 else str(d.day)
    return f"{JOURS[d.weekday()]} {jour} {MOIS[d.month - 1]} {d.year}"


def date_courte(d: dt.date) -> str:
    return f"{JOURS_COURTS[d.weekday()]} {d.day} {MOIS_COURTS[d.month - 1]}"


@dataclass
class Jour:
    """Ce qu'on retient d'un jour pour l'accueil et la page du jour."""
    date: dt.date
    nom: str
    rang: str
    couleur: str
    notes: list[str]

    @property
    def iso(self) -> str:
        return self.date.isoformat()


class Rendu:
    def __init__(self, titre_site: str, traduction: bool = True):
        self.env = Environment(
            loader=FileSystemLoader(RACINE / "gabarits"),
            autoescape=select_autoescape(["html"]),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self.env.globals.update(
            titre_site=titre_site,
            heures=HEURES,
            traduction=traduction,
        )
        self.env.filters["date_longue"] = date_longue
        self.env.filters["date_courte"] = date_courte

    def office(self, office: Office, date: dt.date, heure: Heure, dates: set[dt.date]) -> str:
        i = HEURES.index(heure)
        veille, lendemain = date - dt.timedelta(days=1), date + dt.timedelta(days=1)

        def lien(d: dt.date, h: Heure) -> str | None:
            if d not in dates:
                return None
            return h.slug + ".html" if d == date else f"../{d.isoformat()}/{h.slug}.html"

        precedente = (HEURES[i - 1], lien(date, HEURES[i - 1])) if i > 0 else (HEURES[-1], lien(veille, HEURES[-1]))
        suivante = (HEURES[i + 1], lien(date, HEURES[i + 1])) if i < len(HEURES) - 1 else (HEURES[0], lien(lendemain, HEURES[0]))
        return self.env.get_template("office.html").render(
            racine="..",
            office=office,
            date=date,
            heure=heure,
            veille=veille.isoformat() if veille in dates else None,
            lendemain=lendemain.isoformat() if lendemain in dates else None,
            precedente=precedente,
            suivante=suivante,
        )

    def jour(self, jour: Jour, dates: set[dt.date]) -> str:
        veille, lendemain = jour.date - dt.timedelta(days=1), jour.date + dt.timedelta(days=1)
        return self.env.get_template("jour.html").render(
            racine="..",
            jour=jour,
            date=jour.date,
            veille=veille.isoformat() if veille in dates else None,
            lendemain=lendemain.isoformat() if lendemain in dates else None,
        )

    def accueil(self, jours: list[Jour]) -> str:
        donnees = {
            j.iso: {"nom": j.nom, "rang": j.rang, "couleur": j.couleur, "date": date_longue(j.date)}
            for j in jours
        }
        mois: dict[tuple[int, int], list[Jour]] = {}
        for j in jours:
            mois.setdefault((j.date.year, j.date.month), []).append(j)
        calendrier = []
        for (annee, m), liste in sorted(mois.items()):
            premier = dt.date(annee, m, 1)
            calendrier.append({
                "nom": f"{MOIS[m - 1].capitalize()} {annee}",
                "decalage": premier.weekday(),
                "jours": {j.date.day: j for j in liste},
                "nb": (dt.date(annee + m // 12, m % 12 + 1, 1) - premier).days,
            })
        return self.env.get_template("accueil.html").render(
            racine=".",
            jours=jours,
            calendrier=calendrier,
            donnees=json.dumps(donnees, ensure_ascii=False),
            premier=jours[0] if jours else None,
            dernier=jours[-1] if jours else None,
        )

    def introuvable(self, jours: list[Jour], base: str = "") -> str:
        # La page 404 est servie à n'importe quelle adresse : ses liens
        # doivent donc partir de la racine du site, pas du dossier courant.
        return self.env.get_template("404.html").render(
            racine=base.rstrip("/"),
            premier=jours[0] if jours else None,
            dernier=jours[-1] if jours else None,
        )
