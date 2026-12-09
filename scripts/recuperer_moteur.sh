#!/usr/bin/env bash
# Télécharge le moteur Divinum Officium (textes + scripts Perl) dans vendor/.
# On ne récupère que les dossiers utiles (environ 35 Mo) et une version précise,
# pour que le site généré ne change pas sans qu'on l'ait voulu.
#
# Pour passer à une version plus récente du moteur : remplacer COMMIT par
# l'identifiant voulu (ou par « master ») puis relancer ce script.

set -euo pipefail

COMMIT="2b64046ea8cb29cc8049b4a456b0fc48d92e1330"
DEPOT="https://github.com/DivinumOfficium/divinum-officium.git"
CIBLE="$(cd "$(dirname "$0")/.." && pwd)/vendor/divinum-officium"

if [ -d "$CIBLE/.git" ]; then
  echo "Moteur déjà présent dans $CIBLE : mise à jour vers $COMMIT"
  git -C "$CIBLE" fetch --depth 1 origin "$COMMIT"
  git -C "$CIBLE" checkout --quiet FETCH_HEAD
  exit 0
fi

mkdir -p "$(dirname "$CIBLE")"
git clone --filter=blob:none --no-checkout --depth 1 "$DEPOT" "$CIBLE"
cd "$CIBLE"
git sparse-checkout set \
  web/cgi-bin \
  web/www/horas/Latin \
  web/www/horas/Francais \
  web/www/horas/Ordinarium \
  web/www/Tabulae
git fetch --depth 1 origin "$COMMIT"
git checkout --quiet FETCH_HEAD
echo "Moteur installé dans $CIBLE"
