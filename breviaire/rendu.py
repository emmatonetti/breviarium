"""Mise en page HTML du site (gabarits Jinja2) et fichiers pour les moteurs de recherche."""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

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
    """Ce qu'on retient d'un jour pour l'accueil, le calendrier et la page du jour."""
    date: dt.date
    nom: str
    rang: str
    couleur: str
    notes: list[str]

    @property
    def iso(self) -> str:
        return self.date.isoformat()


class Rendu:
    def __init__(self, titre_site: str, *, traduction: bool = True, url: str = "",
                 google: str = "", debut: dt.date | None = None, fin: dt.date | None = None):
        self.url = url.rstrip("/")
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
            url_site=self.url,
            google=google,
            debut=debut,
            fin=fin,
            canonique=self.canonique,
        )
        self.env.filters["date_longue"] = date_longue
        self.env.filters["date_courte"] = date_courte
        self.env.filters["json"] = lambda v: json.dumps(v, ensure_ascii=False)

    # Adresse complète d'une page, pour les balises canoniques et le plan du site.
    # « index.html » s'écrit comme le dossier qui le contient.
    def canonique(self, chemin: str) -> str:
        if not self.url:
            return ""
        if chemin.endswith("index.html"):
            chemin = chemin[: -len("index.html")]
        return f"{self.url}/{chemin}"

    def _page(self, gabarit: str, **contexte) -> str:
        return self.env.get_template(gabarit).render(**contexte)

    def office(self, office: Office, date: dt.date, heure: Heure, dates: set[dt.date]) -> str:
        i = HEURES.index(heure)
        veille, lendemain = date - dt.timedelta(days=1), date + dt.timedelta(days=1)

        def lien(d: dt.date, h: Heure) -> str | None:
            if d not in dates:
                return None
            return h.slug + ".html" if d == date else f"../{d.isoformat()}/{h.slug}.html"

        precedente = (HEURES[i - 1], lien(date, HEURES[i - 1])) if i > 0 else (HEURES[-1], lien(veille, HEURES[-1]))
        suivante = (HEURES[i + 1], lien(date, HEURES[i + 1])) if i < len(HEURES) - 1 else (HEURES[0], lien(lendemain, HEURES[0]))
        return self._page(
            "office.html",
            racine="..",
            chemin=f"{date.isoformat()}/{heure.slug}.html",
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
        return self._page(
            "jour.html",
            racine="..",
            chemin=f"{jour.iso}/index.html",
            jour=jour,
            date=jour.date,
            veille=veille.isoformat() if veille in dates else None,
            lendemain=lendemain.isoformat() if lendemain in dates else None,
        )

    def accueil(self, jours: list[Jour]) -> str:
        return self._page("accueil.html", racine=".", chemin="index.html", jours=jours)

    def calendrier(self, jours: list[Jour]) -> str:
        mois: dict[tuple[int, int], list[Jour]] = {}
        for j in jours:
            mois.setdefault((j.date.year, j.date.month), []).append(j)
        liste = []
        for (annee, m), js in sorted(mois.items()):
            premier = dt.date(annee, m, 1)
            liste.append({
                "nom": f"{MOIS[m - 1].capitalize()} {annee}",
                "decalage": premier.weekday(),
                "jours": {j.date.day: j for j in js},
                "nb": (dt.date(annee + m // 12, m % 12 + 1, 1) - premier).days,
            })
        return self._page("calendrier.html", racine=".", chemin="calendrier.html", calendrier=liste,
                          premier=jours[0] if jours else None, dernier=jours[-1] if jours else None)

    def apropos(self) -> str:
        return self._page("apropos.html", racine=".", chemin="apropos.html")

    def introuvable(self, base: str = "") -> str:
        # La page 404 est servie à n'importe quelle adresse : ses liens
        # doivent donc partir de la racine du site, pas du dossier courant.
        return self._page("404.html", racine=base.rstrip("/"), chemin="404.html")

    # ------------------------------------------------------------------
    # Pour les moteurs de recherche

    def plan_du_site(self, chemins: list[str]) -> str:
        """sitemap.xml : la liste de toutes les pages, pour Google et les autres."""
        aujourdhui = dt.date.today().isoformat()
        lignes = ['<?xml version="1.0" encoding="UTF-8"?>',
                  '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for c in chemins:
            lignes.append(f"  <url><loc>{xml_escape(self.canonique(c))}</loc><lastmod>{aujourdhui}</lastmod></url>")
        lignes.append("</urlset>")
        return "\n".join(lignes) + "\n"

    def robots(self) -> str:
        texte = "User-agent: *\nAllow: /\n"
        if self.url:
            texte += f"\nSitemap: {self.url}/sitemap.xml\n"
        return texte
