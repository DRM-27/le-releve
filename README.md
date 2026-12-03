# PlayLedgers

**Site : [playledgers.com](https://playledgers.com)** · [English](https://playledgers.com/en/) · [Live Roblox rankings](https://playledgers.com/en/classement/) · [Open data](https://playledgers.com/en/donnees/)

Independent data media about Roblox: the most-played games, measured every hour from Roblox's public APIs, with every number linked to its source. Available in English, French, Spanish and Brazilian Portuguese. The raw hourly readings are in `data/` (see the methodology on the site).

Média de données indépendant sur Roblox. Chaque chiffre publié est calculé par programme à partir de relevés publics et relié à sa source.

Non affilié à Roblox Corporation.

## Comment ça marche

| Étape | Qui | Fichiers |
|---|---|---|
| Relevé toutes les heures (API web publiques de Roblox) | GitHub Actions, `tools/collect.py` | `data/snapshots/`, `data/sorts/`, `data/games.csv` |
| Calcul des faits de la veille | `tools/facts.py` | `data/jours/`, `facts/` |
| Rédaction d’un brouillon avec des jetons `{{clé}}` | agent rédacteur (CHAMAWN) | `drafts/` |
| Vérification : aucun chiffre sans source | `tools/verify.py` | |
| Publication | déplacement vers `content/articles/` | |
| Site, classement en direct, flux RSS | `tools/build.py`, GitHub Pages | `_site/` |

Règles de rédaction : [REDACTION.md](REDACTION.md). Méthode publique : [content/methode.md](content/methode.md).

## Adresses des pages de jeux (depuis le 03/12/2026)

- **Une adresse par jeu, jamais modifiée** : `/jeux/<nom-nettoyé>-<id>/`, fixée la première fois que le jeu est vu et gardée dans `data/adresses.json` (`tools/adresses.py`, à chaque relevé). Ne modifie jamais une adresse existante du registre, même si le jeu change de nom.
- **Anciennes adresses** : toute adresse `/jeux/<n'importe quoi>-<id>/` qui n'existe pas est redirigée (301) vers la page actuelle du jeu, dans la même langue, par `functions/_middleware.js` (Cloudflare Pages Functions, seulement sur les pages de jeux : `_routes.json`).
- **Pages proposées à Google** : une fiche de jeu n'est indexable qu'avec 7 jours d'historique et un vrai public (pic d'au moins 5 000 joueurs sur la période suivie, ou rang actuel dans le top 200). Les autres restent en ligne en `noindex, follow` et hors du sitemap (`tools/explore.py`, `indexable`).
- **Mesure d'audience** : Cloudflare Web Analytics, site du compte qui héberge le domaine (`config.json` › `analytics`). Une visite de `https://playledgers.com/?moi=1` arrête de compter ce navigateur ; `?moi=0` le compte de nouveau.

## Commandes

```
python tools/facts.py 2026-10-20        # faits d'une journée
python tools/verify.py drafts/x.md      # vérifie un brouillon
python tools/render.py 2026-10-20 social/x/x.txt   # post X vérifié, en texte final
python tools/build.py --drafts          # construit le site (et les brouillons) dans _site/
python tools/regen_faits.py --tous      # recalcule les faits passés avec les règles actuelles, sans changer les noms de l'époque
python tests/test_correctifs.py         # tests des correctifs (données fictives)
```

## Données

Les relevés sont publiés sous licence [ODbL](https://opendatacommons.org/licenses/odbl/1-0/). Le code est sous licence MIT. La police Schibsted Grotesk est sous licence SIL OFL.
