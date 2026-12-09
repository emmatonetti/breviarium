"""Analyse de la page produite par le moteur Divinum Officium.

Le moteur rend chaque heure comme un tableau à deux colonnes (latin à
gauche, traduction à droite). Chaque ligne du tableau est une « section »
de l'office (ouverture, psaume, capitule…). À l'intérieur, les lignes sont
séparées par des <br/>.

On convertit ce HTML ancien (balises FONT, couleurs en dur) en un HTML
minimal et propre, avec quelques classes que la feuille de style connaît :

  span.r     texte rouge (rubriques, ℣, ℟, astérisques)
  span.sm    petit texte (numéros de versets, notes)
  span.ini   lettrine (première lettre d'un paragraphe)
  span.croix signe de croix ✠
  span.n     mot en noir à l'intérieur d'une rubrique

Puis on classe chaque ligne : titre, sous-titre, rubrique, verset, texte
ou vide.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

from .heures import PAR_NOM_MOTEUR


@dataclass
class Ligne:
    # "titre" | "soustitre" | "reference" | "rubrique" | "verset" | "texte" | "vide"
    # ou "manque" : case laissée vide en face d'une ligne sans correspondant.
    genre: str
    html: str
    note: str = ""  # pour un titre : la petite note entre accolades


@dataclass
class Bloc:
    latin: list[Ligne]
    traduction: list[Ligne]

    @property
    def aligne(self) -> bool:
        """Vrai si les deux colonnes se correspondent ligne à ligne."""
        if len(self.latin) != len(self.traduction):
            return False
        return all(
            (a.genre == "vide") == (b.genre == "vide")
            for a, b in zip(self.latin, self.traduction)
        )

    @property
    def paires(self):
        return list(zip(self.latin, self.traduction))

    @property
    def titre(self) -> Ligne | None:
        for l in self.latin:
            if l.genre != "vide":
                return l if l.genre == "titre" else None
        return None


@dataclass
class Office:
    jour: str
    rang: str
    couleur: str
    notes: list[str]
    titre: str
    blocs: list[Bloc] = field(default_factory=list)


# --------------------------------------------------------------------------
# Conversion du HTML du moteur en HTML propre, ligne par ligne


class _Convertisseur(HTMLParser):
    def __init__(self, heure_lien):
        super().__init__(convert_charrefs=True)
        self.lignes: list[str] = []
        self.courante: list[str] = []
        self.pile: list[tuple[str, str]] = []  # (balise d'origine, balise émise ou "")
        self.heure_lien = heure_lien

    # -- utilitaires
    def _ouvrir(self, balise: str, emise: str):
        self.pile.append((balise, emise))
        if emise:
            self.courante.append(emise)

    def _fermer(self, balise: str):
        # On ferme jusqu'à la balise correspondante (le HTML du moteur est
        # parfois mal imbriqué : on reste tolérant).
        for i in range(len(self.pile) - 1, -1, -1):
            if self.pile[i][0] == balise:
                for _, emise in reversed(self.pile[i:]):
                    if emise:
                        self.courante.append(_fermeture(emise))
                rouverts = self.pile[i + 1 :]
                del self.pile[i:]
                for b, e in rouverts:
                    self._ouvrir(b, e)
                return

    def _saut(self):
        for _, emise in reversed(self.pile):
            if emise:
                self.courante.append(_fermeture(emise))
        self.lignes.append("".join(self.courante))
        self.courante = [e for _, e in self.pile if e]

    # -- HTMLParser
    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "br":
            self._saut()
            return
        if tag == "font":
            classes = []
            couleur = a.get("color", "").lower()
            taille = a.get("size", "").strip()
            if couleur in ("red", "maroon"):
                classes.append("r")
            if taille in ("1", "-1", "-2"):
                classes.append("sm")
            elif taille == "+1":
                classes.append("gd")
            elif taille == "+2":
                classes.append("ini")
            self._ouvrir("font", f'<span class="{" ".join(classes)}">' if classes else "")
        elif tag == "span":
            classes = []
            style = a.get("style", "").replace(" ", "").lower()
            if "nigra" in a.get("class", ""):
                classes.append("n")
            if "color:red" in style:
                classes.append("r")
            if "font-size:1.25em" in style:
                classes.append("croix")
            self._ouvrir("span", f'<span class="{" ".join(classes)}">' if classes else "")
        elif tag in ("i", "b"):
            self._ouvrir(tag, f"<{tag}>")
        elif tag == "a":
            m = re.search(r"hset\('(\w+)'\)", a.get("onclick", ""))
            slug = PAR_NOM_MOTEUR.get(m.group(1)) if m else None
            self._ouvrir("a", f'<a href="{self.heure_lien(slug)}">' if slug else "")
        else:
            # Balises sans intérêt pour nous (div, p, td…) : on garde le texte.
            self._ouvrir(tag, "")

    def handle_startendtag(self, tag, attrs):
        if tag == "br":
            self._saut()

    def handle_endtag(self, tag):
        self._fermer(tag)

    def handle_data(self, data):
        data = data.replace("\xa0", " ").replace(" ", " ").replace("\r", "")
        data = re.sub(r"\s*\n\s*", " ", data)
        self.courante.append(html.escape(data, quote=False))

    def terminer(self) -> list[str]:
        self.close()
        self._saut()
        return self.lignes


def _fermeture(balise_ouvrante: str) -> str:
    nom = re.match(r"<(\w+)", balise_ouvrante).group(1)
    return f"</{nom}>"


def _texte(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def _nettoyer(ligne: str) -> str:
    ligne = re.sub(r'<span class="[^"]*">\s*</span>', "", ligne)
    ligne = re.sub(r"<(i|b)>\s*</\1>", "", ligne)
    ligne = re.sub(r"\s{2,}", " ", ligne)
    # Le moteur marque d'un ‡ l'endroit où l'antienne reprend dans le psaume :
    # utile pour le chant au chœur, déroutant pour la lecture. On le retire.
    ligne = re.sub(r'\s*<span class="r sm">‡</span>', "", ligne).replace("‡", "")
    # Astérisque de la médiante et flexe : en rouge, comme dans un bréviaire imprimé.
    ligne = re.sub(r"(?<=\s)([*†])(?=\s|$)", r'<span class="r">\1</span>', ligne)
    ligne = re.sub(r"\s{2,}", " ", ligne)
    return ligne.strip()


_TITRE = re.compile(
    r'^<span class="r gd"><b><i>(?P<t>.+?)</i></b></span>\s*'
    r'(?:<span class="sm">\s*\{(?P<n>.*?)\}\s*</span>)?\s*$'
)
_SOUSTITRE = re.compile(
    r'^<span class="r"><i>(?P<t>[^<]+)</i></span>\s*(?:<span class="sm">\s*\[\d+\]\s*</span>)?\s*$'
)
_RUBRIQUE_PETITE = re.compile(r'^<span class="r sm">(?P<t>.*)</span>$')
_RUBRIQUE_ITALIQUE = re.compile(r'^<span class="r"><i>(?P<t>.*)</i></span>$')
_VERSET = re.compile(r'^<span class="r sm">\d+:\d+[a-z]?</span>')
_MANQUANT = re.compile(r"^\S+(?: \S+)? is missing$")
_REFERENCE = re.compile(r"^(?:\d )?[A-Z][A-Za-zæ]{0,6}\.? \d+:\d[\d\-a-z, .:]*$")


def _classer(ligne: str) -> Ligne:
    texte = _texte(ligne)
    if not texte:
        return Ligne("vide", "")
    if _MANQUANT.match(texte):
        return Ligne("rubrique", "(traduction indisponible)")
    m = _TITRE.match(ligne)
    if m:
        # La note est gardée en texte brut (le gabarit l'échappe). On retire
        # l'indication technique de schéma de psaumes (« Laudes:2 »).
        note = html.unescape(m.group("n") or "").strip()
        note = re.sub(r"^\w+:\d+\s+", "", note)
        return Ligne("titre", m.group("t"), note)
    if "{omittitur}" in texte or "{omises}" in texte or "{omis}" in texte:
        nom = _texte(ligne.split("{")[0])
        return Ligne("titre", html.escape(nom, quote=False), "omis")
    m = _SOUSTITRE.match(ligne)
    if m and len(m.group("t")) < 60:
        if _REFERENCE.match(m.group("t").strip()):
            return Ligne("reference", m.group("t"))
        return Ligne("soustitre", m.group("t"))
    if _RUBRIQUE_PETITE.match(ligne) and not _VERSET.match(ligne):
        return Ligne("rubrique", _RUBRIQUE_PETITE.match(ligne).group("t"))
    m = _RUBRIQUE_ITALIQUE.match(ligne)
    if m and "</span>" not in m.group("t"):
        return Ligne("rubrique", m.group("t"))
    if _VERSET.match(ligne):
        return Ligne("verset", ligne)
    return Ligne("texte", ligne)


def convertir_cellule(fragment: str, heure_lien) -> list[Ligne]:
    # Les liens « Top / Next » du moteur ne nous servent à rien.
    fragment = re.sub(r"(?is)<DIV ALIGN='right'>.*?</DIV>", "", fragment)
    c = _Convertisseur(heure_lien)
    c.feed(fragment)
    lignes = [_classer(_nettoyer(l)) for l in c.terminer()]
    # On retire les lignes vides en tête et en fin, et les vides doubles.
    propres: list[Ligne] = []
    for l in lignes:
        if l.genre == "vide" and (not propres or propres[-1].genre == "vide"):
            continue
        propres.append(l)
    while propres and propres[-1].genre == "vide":
        propres.pop()
    return propres


# --------------------------------------------------------------------------
# Alignement des deux colonnes
#
# Le plus souvent, latin et traduction ont exactement le même nombre de
# lignes. Mais le psautier français coupe parfois un verset en deux, ou une
# ligne vide manque d'un côté. On aligne alors les deux colonnes en se
# fondant sur les numéros de versets et le genre des lignes (℣, ℟, Ant.…),
# et on laisse une case vide en face de ce qui n'a pas de correspondant.


def _cle(l: Ligne) -> str:
    if l.genre == "verset":
        m = re.match(r'<span class="r sm">(\d+:\d+)', l.html)
        return "v" + (m.group(1) if m else "")
    if l.genre == "texte":
        t = _texte(l.html)
        for prefixe in ("Ant.", "℣.", "℟.", "V.", "R."):
            if t.startswith(prefixe):
                return prefixe
        return "texte"
    return l.genre


def aligner(latin: list[Ligne], trad: list[Ligne]) -> tuple[list[Ligne], list[Ligne]]:
    from difflib import SequenceMatcher

    def vis_a_vis(l: Ligne) -> Ligne:
        return Ligne("vide" if l.genre == "vide" else "manque", "")

    a, b = [], []
    sm = SequenceMatcher(None, [_cle(l) for l in latin], [_cle(l) for l in trad], autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        gauche, droite = latin[i1:i2], trad[j1:j2]
        commun = min(len(gauche), len(droite)) if op in ("equal", "replace") else 0
        for k in range(commun):
            a.append(gauche[k])
            b.append(droite[k])
        for l in gauche[commun:]:
            a.append(l)
            b.append(vis_a_vis(l))
        for l in droite[commun:]:
            a.append(vis_a_vis(l))
            b.append(l)
    return a, b


# --------------------------------------------------------------------------
# Analyse d'une page complète

# Le moteur colore le nom du jour selon la couleur liturgique, avec ses
# propres conventions d'affichage (le blanc s'écrit en noir, le noir en gris,
# les fêtes de la Vierge en bleu).
COULEURS = {
    "purple": "violet",
    "deeppink": "rose",
    "red": "rouge",
    "green": "vert",
    "grey": "noir",
    "gray": "noir",
    "blue": "blanc",
    "black": "blanc",
    "": "blanc",
}


def analyser(page: str, heure_lien=lambda slug: f"{slug}.html") -> Office:
    debut_tableau = re.search(r"(?i)<H2", page)
    entete = page[: debut_tableau.start()] if debut_tableau else ""
    entete = re.sub(r"^Content-type:.*\n", "", entete)

    # Première ligne de l'en-tête : <P ALIGN=CENTER><FONT COLOR="…">Nom du jour</FONT>
    # (pas d'attribut COLOR pour les fêtes en blanc).
    m = re.search(r"(?is)<P ALIGN=CENTER>\s*<FONT([^>]*)>(.*?)</FONT>", entete)
    attributs = m.group(1) if m else ""
    c = re.search(r'(?i)COLOR="(\w+)"', attributs)
    couleur = COULEURS.get(c.group(1).lower() if c else "", "blanc")
    jour = _texte(m.group(2)) if m else ""
    m = re.search(r'(?is)<SPAN STYLE="color:maroon;">(.*?)</SPAN>', entete)
    rang = _texte(m.group(1)) if m else ""
    notes = []
    for morceau in re.split(r"(?i)<br\s*/?>|</P>", entete)[1:]:
        t = _texte(morceau)
        if t and t not in (jour, rang):
            notes.append(t)

    m = re.search(r"(?is)<H2[^>]*>(.*?)</H2>", page)
    titre = _texte(m.group(1)) if m else ""

    office = Office(jour=jour, rang=rang, couleur=couleur, notes=notes, titre=titre)
    tableau = page[debut_tableau.end():] if debut_tableau else page
    for rangee in re.split(r"(?i)<TR>", tableau)[1:]:
        cellules = re.split(r"(?i)<TD[^>]*>", rangee)[1:]
        if not cellules:
            continue
        cellules = [re.split(r"(?i)</TD>", c)[0] for c in cellules]
        latin = convertir_cellule(cellules[0], heure_lien)
        trad = convertir_cellule(cellules[1], heure_lien) if len(cellules) > 1 else []
        if not (latin or trad):
            continue
        bloc = Bloc(latin, trad)
        if trad and not bloc.aligne:
            bloc = Bloc(*aligner(latin, trad))
        office.blocs.append(bloc)
    return office
