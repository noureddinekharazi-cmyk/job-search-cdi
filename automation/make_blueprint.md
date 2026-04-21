# Alternative no-code — Make.com (ex-Integromat)

Si tu ne veux pas faire tourner Python sur ton poste, tu peux bâtir un scénario no-code sur [Make](https://www.make.com/) qui :

1. Pull les offres France Travail via HTTP + Apec via HTTP chaque matin
2. Filtre par mots-clés, âge, localisation
3. Push les nouvelles offres dans un Google Sheets partagé
4. T'envoie un email de résumé

**Coût** : plan gratuit Make = 1000 opérations / mois → largement suffisant si tu limites à 2 runs / jour.

---

## Architecture du scénario

```
[Schedule 07h] → [HTTP GET France Travail token]
                ↓
                [HTTP GET France Travail search]
                ↓
                [Iterator résultats]
                ↓
                [Filter mots-clés + fraîcheur + localisation]
                ↓
                [Google Sheets search row by URL]
                ↓
                [Router]
                ├── Si row absente → [Google Sheets add row]
                └── Si row présente → [Google Sheets update "last_seen_at"]
                ↓
                [Email si score ≥ 70]
```

En parallèle :

```
[Schedule 07h] → [HTTP POST Apec search JSON] → [Iterator] → même filtre → même Sheets
```

---

## Étapes détaillées

### 1. Créer le Google Sheets cible

Feuille avec colonnes (ligne 1) :

```
id | source | company | title | url | location | posted_at | score | status | notes | first_seen_at | last_seen_at
```

### 2. Créer un OAuth2 Connection pour France Travail

Make → Connections → New → "HTTP" OAuth2
- Authorization URL : (non applicable, client_credentials pur)
- Token URL : `https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=/partenaire`
- Client ID / Secret : ceux de ta `.env`
- Scope : `api_offresdemploiv2 o2dsoffre`

### 3. Module HTTP "Search France Travail"

- Method : GET
- URL : `https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search`
- Headers : `Authorization: Bearer {{token}}`
- Query params :
  - `motsCles` : `CRM Manager,Marketing Automation,Data Marketing`
  - `typeContrat` : `CDI`
  - `minCreationDate` : `{{formatDate(addDays(now; -21); "YYYY-MM-DDTHH:mm:ssZ")}}`
  - `maxCreationDate` : `{{formatDate(now; "YYYY-MM-DDTHH:mm:ssZ")}}`
  - `range` : `0-149`

### 4. Iterator + Filter

Filter conditions (toutes doivent être vraies) :

- `intitule` CONTAINS one of : CRM, Marketing Automation, Growth, Data Marketing, Lifecycle, Marketing Ops
- `intitule` DOES NOT CONTAIN : stage, alternance, stagiaire
- `dateCreation` ≥ addDays(now, -21)
- `lieuTravail.libelle` matches regex "France" OR code postal starts 01–95 / 2A / 2B

### 5. Module "Google Sheets Search row"

Cherche si `id` existe déjà. Si non → Add row. Si oui → Update (last_seen_at).

### 6. Email si score ≥ 70

Module Email (ou Slack / Telegram bot à ton choix) :

Trigger : score ≥ 70 sur une row nouvellement insérée.
Contenu :

```
Sujet : [job-search] Nouvelle offre score {{score}} — {{company}}
Corps : {{title}} — {{location}}
        {{url}}
```

---

## Alternative plus simple : RSS France Travail

France Travail expose des flux RSS par recherche sauvegardée (site grand public, pas besoin de développeur) :

1. Va sur https://candidat.francetravail.fr
2. Fais une recherche avec tes filtres (CDI + mots-clés + France)
3. Sauvegarde la recherche et récupère l'URL du flux RSS (icône orange en bas de page)
4. Dans Make : module RSS → polling toutes les heures → même pipeline filter + Sheets

Plus simple mais moins flexible (pas de scoring).

---

## Quand préférer l'approche no-code

| Situation | Recommandation |
|---|---|
| Tu veux lancer en 30 min, pas maintenir du code | Make + RSS |
| Tu veux un scoring custom précis | Python local (ce repo) |
| Ton poste n'est pas toujours allumé 7h du matin | Make (tourne sur serveurs Make) |
| Tu as peur de maintenir un venv Python | Make |
| Tu veux du full contrôle et zéro coût récurrent | Python local |

---

## Apify / PhantomBuster pour LinkedIn

Pour aller plus loin côté LinkedIn (zone grise côté ToS) :

- **Apify** : actor "LinkedIn Jobs Scraper" (~10$ / 1000 résultats). Relativement fiable, renvoie JSON. **Attention** : peut déclencher des alertes sur ton compte si tu utilises ton cookie.
- **PhantomBuster** : "LinkedIn Sales Navigator Search Export" — plus safe car tu fournis un cookie sans authentifier Phantom. Export CSV → dépôt dans `data/imports/` → `python -m scraper.cli run --source csv_import`.

**Recommandation** : si tu passes par là, n'utilise pas ton compte LinkedIn principal mais un second compte "veille" pour absorber le risque.
