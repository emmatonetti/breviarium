"""Les huit heures de l'office, dans l'ordre de la journée.

Chaque heure a :
- slug      : nom du fichier généré (laudes.html…)
- commande  : nom de l'heure pour le moteur Divinum Officium (prayLaudes…)
- nom       : nom français affiché
- latin     : nom latin affiché
- moment    : indication de l'heure à laquelle on la dit
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Heure:
    slug: str
    commande: str
    nom: str
    latin: str
    moment: str


HEURES = [
    Heure("matines", "Matutinum", "Matines", "Ad Matutinum", "la nuit ou tôt le matin"),
    Heure("laudes", "Laudes", "Laudes", "Ad Laudes", "à l’aurore"),
    Heure("prime", "Prima", "Prime", "Ad Primam", "vers 6 h, avant le travail"),
    Heure("tierce", "Tertia", "Tierce", "Ad Tertiam", "vers 9 h"),
    Heure("sexte", "Sexta", "Sexte", "Ad Sextam", "vers midi"),
    Heure("none", "Nona", "None", "Ad Nonam", "vers 15 h"),
    Heure("vepres", "Vesperae", "Vêpres", "Ad Vesperas", "au coucher du soleil"),
    Heure("complies", "Completorium", "Complies", "Ad Completorium", "avant de dormir"),
]

PAR_SLUG = {h.slug: h for h in HEURES}

# Le moteur insère parfois un lien vers une autre heure (« … à moins de dire
# Laudes séparément »). On le convertit en lien vers notre propre page.
PAR_NOM_MOTEUR = {
    "Matutinum": "matines",
    "Laudes": "laudes",
    "Prima": "prime",
    "Tertia": "tierce",
    "Sexta": "sexte",
    "Nona": "none",
    "Vesperae": "vepres",
    "Vespera": "vepres",
    "Completorium": "complies",
}
