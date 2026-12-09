# Bréviaire romain

Un site statique qui donne, pour chaque jour, les huit heures de l’office
divin selon le **bréviaire romain de 1962** (psautier de saint Pie X,
rubriques de 1960) : Matines, Laudes, Prime, Tierce, Sexte, None, Vêpres et
Complies, en latin avec la traduction française en regard.

Les textes et le calendrier liturgique sont calculés par le moteur libre
[Divinum Officium](https://github.com/DivinumOfficium/divinum-officium)
(licence MIT). Ce projet l’appelle jour par jour, nettoie ce qu’il produit
et le met en page.

Le site est **statique** : de simples fichiers HTML, sans serveur ni base de
données. Il peut donc être hébergé gratuitement (GitHub Pages, Netlify,
Cloudflare Pages…) et il s’affiche très vite, même avec un mauvais réseau
dans une église.

## Ce que fait le site

- **Un accueil qui ouvre directement l’office du moment** : l’heure qui
  correspond au jour et à l’heure où l’on ouvre le site (voir les plages
  plus bas), sans changer d’adresse. Sous l’office, une courte présentation.
- **Un menu « Autre office »** en haut de chaque page : revenir à l’office du
  moment, choisir un jour et une heure, ouvrir le calendrier ou la page
  « À propos ».
- **Une page par heure et par jour**, avec le latin et le français côte à côte
  sur ordinateur, ou ligne sous ligne sur téléphone.
- **Une page par jour**, avec le nom du jour liturgique, son rang, sa couleur
  et les liens vers les huit heures. L’heure du moment y est signalée.
- **Un calendrier** (`calendrier.html`) de tous les jours disponibles, et une
  page **« À propos »** (`apropos.html`) qui présente le bréviaire de 1962.
- **Des réglages** (bouton « Aa ») : latin seul, français seul ou les deux ;
  taille du texte ; thème clair ou sombre pour prier la nuit. Ils sont gardés
  dans le navigateur.
- **Un signet** en haut à droite de chaque page, aux couleurs liturgiques du
  jour (violet, blanc, rouge, vert, rose ou noir).
- Les flèches ← et → du clavier passent au jour précédent ou suivant.

## Installation sur ton Mac

Il faut Python 3.10 ou plus récent, Perl (déjà installé sur macOS) et Git.

```bash
cd breviarium
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
bash scripts/recuperer_moteur.sh      # télécharge le moteur (≈ 50 Mo), une seule fois
```

## Générer le site

```bash
python -m breviaire.construire
```

Par défaut, le site couvre la semaine passée et les quatre mois à venir
(128 jours). Il est écrit dans le dossier `site/`. Comptes environ une minute
par mois de jours générés.

Quelques options :

```bash
# Un mois précis
python -m breviaire.construire --debut 2027-03-01 --jours 31

# Seulement certaines heures
python -m breviaire.construire --heures laudes vepres complies

# Latin seul (voir la remarque sur les traductions plus bas)
python -m breviaire.construire --sans-traduction

# Avec l'adresse publique du site (balises canoniques, sitemap.xml)
python -m breviaire.construire --url https://ton-identifiant.github.io/breviarium

# Toutes les options
python -m breviaire.construire --help
```

Pour regarder le résultat :

```bash
python3 -m http.server --directory site 8000
```

puis ouvrir <http://localhost:8000>.

## Mettre le site en ligne avec GitHub Pages

1. Crée un dépôt sur GitHub et envoie-y ce dossier (le site généré et le
   moteur ne sont pas envoyés : voir `.gitignore`).
2. Dans le dépôt : **Settings → Pages → Build and deployment → Source :
   GitHub Actions**.
3. Le fichier `.github/workflows/publier.yml` fait le reste : à chaque envoi
   sur la branche `main`, GitHub télécharge le moteur, génère le site et le
   publie. Le site est alors à l’adresse
   `https://<ton-identifiant>.github.io/<nom-du-dépôt>/`.

Le site en ligne couvre une **période fixe**, de l’Avent 2026 au 2 janvier
2029, et ne se régénère pas tout seul. Pour la prolonger, change `DEBUT` et
`JOURS` au début du workflow, puis envoie la modification. Compte environ
0,43 Mo par jour généré : GitHub Pages accepte jusqu’à 1 Go, soit à peu près
six ans.

Tu peux aussi lancer une publication à la main depuis l’onglet **Actions →
Publier le site → Run workflow**, en choisissant le premier jour et le
nombre de jours.

Pour un nom de domaine à toi (par exemple `breviaire.fr`), ajoute-le dans
**Settings → Pages → Custom domain** : le workflow récupère tout seul la
nouvelle adresse au prochain envoi.

## Être trouvé sur Google

Le site est préparé pour les moteurs de recherche :

- chaque page a un titre et une description qui disent ce qu’elle contient
  (« Laudes du mercredi 9 décembre 2026 — Bréviaire romain 1962
  latin-français »…) ;
- l’accueil et la page « À propos » présentent le bréviaire de saint Pie X,
  les rubriques de 1960 et l’office d’avant Vatican II ;
- chaque page indique son adresse officielle (balise canonique), une image
  et un résumé pour les partages (WhatsApp, réseaux sociaux…), et des
  données structurées (schema.org) ;
- le fichier `sitemap.xml` liste toutes les pages.

Pour que Google le découvre vite :

1. Va sur <https://search.google.com/search-console>, ajoute une propriété
   **« Préfixe de l’URL »** avec l’adresse complète du site
   (`https://ton-identifiant.github.io/breviarium/`).
2. Choisis la vérification par **balise HTML**. Google te donne une balise
   `<meta name="google-site-verification" content="XXXX">` : copie seulement
   le code `XXXX` dans la ligne `GOOGLE: ""` au début du workflow, envoie la
   modification, attends la fin de la publication, puis clique sur
   « Vérifier ».
3. Dans **Sitemaps**, ajoute `sitemap.xml`.

Le référencement prend ensuite quelques jours à quelques semaines. Les liens
vers le site depuis d’autres pages (un blog, une paroisse, un réseau social)
l’aident beaucoup.

## Organisation du code

```
breviaire/
  heures.py       les huit heures : noms, moments, commande du moteur
  moteur.py       appel du moteur Perl (un appel par heure et par jour)
  analyse.py      conversion du HTML du moteur en texte propre, ligne par ligne
  rendu.py        mise en page avec les gabarits
  construire.py   le programme principal (options, parallélisme, écriture des fichiers)
gabarits/         gabarits HTML (Jinja2) : accueil, office, jour, calendrier,
                  à propos, page 404, barre du haut et menus
statique/         feuille de style, script, icônes, image de partage
engine/perlstub/  petit remplaçant du module Perl CGI, pour lancer le moteur sans serveur
scripts/          téléchargement du moteur
.github/workflows/publier.yml   génération et publication automatiques
```

Ce qu’on modifie le plus souvent :

- **L’apparence** : `statique/style.css`. Les couleurs sont regroupées au
  début du fichier (`--rubrique` pour le rouge, `--violet`, `--vert`… pour les
  signets).
- **Les plages horaires de « l’office du moment »** : la liste `PLAGES` dans
  `statique/app.js`. Par défaut : Complies de la veille avant 4 h, Matines
  dès 4 h, Laudes dès 6 h 30, Prime dès 8 h 30, Tierce dès 9 h 30, Sexte dès
  11 h 30, None dès 14 h, Vêpres dès 17 h, Complies dès 20 h 30.
- **Les textes de présentation** : `gabarits/accueil.html` (sous l’office du
  moment) et `gabarits/apropos.html`.
- **Les noms et les moments des heures** : `breviaire/heures.py`.
- **La version des rubriques** : l’option `--version` (par défaut
  `Rubrics 1960 - 1960`). Le moteur connaît aussi `Divino Afflatu - 1954`
  (le bréviaire de Pie X avant les réformes de 1955), `Reduced - 1955` et
  `Tridentine - 1570`.

## Remarques

- **Le moteur est figé sur une version précise** (`COMMIT` dans
  `scripts/recuperer_moteur.sh`), pour que le site ne change pas sans que tu
  le décides. Pour profiter des corrections récentes de Divinum Officium,
  remplace cet identifiant et relance le script.
- **Traductions françaises.** D’après les crédits de Divinum Officium, le
  psautier français vient de la Bible de Fillion et le Nouveau Testament de
  Crampon (domaine public), mais les traductions du propre sont « l’œuvre et
  la propriété de l’abbaye Sainte-Madeleine du Barroux ». Pour un site public
  et largement diffusé, demande d’abord l’autorisation de l’abbaye, ou génère
  le site en latin seul avec `--sans-traduction`.
- Quand une traduction manque dans le moteur, la page affiche « (traduction
  indisponible) » à la place.
- Pour Matines, le moteur enchaîne directement avec les Laudes (« Reliqua
  omittuntur… ») ; le lien dans la page mène aux Laudes du même jour.
