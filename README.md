# job-search-cdi

Système personnel de recherche d'emploi CDI + stratégie carrière pour Nour Eddine Kharazi.

**Cible** : CDI France métropolitaine, prise de poste septembre 2026.
**Profil** : CRM & Marketing Automation / Data Marketing / Growth.

## Ce que fait ce dépôt

Deux livrables couplés :

1. **Stratégie carrière** (`docs/`) — diagnostic, trajectoires, plan d'action, roadmap hebdomadaire avril→juin 2026, organisation personnelle, erreurs à éviter, actions immédiates.
2. **Agrégateur d'offres** (`scraper/`) — Python + SQLite qui ingère APIs officielles (France Travail, Apec) et pages publiques (Welcome to the Jungle, HelloWork), déduplique, score de priorité 0-100, export Excel trié.

## Arborescence

```
├── docs/           # 7 documents stratégie
├── config/         # search_config.yaml (mots-clés, scoring, filtres)
├── scraper/        # code Python
├── data/           # SQLite + export Excel (gitignorés)
└── automation/     # cron + alternative no-code Make
```

## Quickstart

### 1. Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configuration

```bash
cp .env.example .env
```

Puis éditer `.env` :

- **France Travail** (obligatoire) : créer un compte sur https://francetravail.io, créer une application, s'abonner à l'API "Offres d'emploi v2", coller `client_id` et `client_secret`.
- **Apec** : pas de clé requise.
- **WTTJ / HelloWork** : pas de clé, juste renseigner un `SCRAPER_USER_AGENT` avec ton email pour être joignable.

### 3. Premier run

```bash
# Test sur une seule source, sans écrire en base
python -m scraper.cli run --source france_travail --dry-run

# Run complet toutes sources
python -m scraper.cli run

# Ouvrir l'export
open data/jobs.xlsx   # macOS
xdg-open data/jobs.xlsx   # Linux
```

### 4. Import CSV LinkedIn / Indeed (manuel)

LinkedIn et Indeed ne sont pas scrapés (ToS + risque de ban). Le workflow propre :

1. Recherche manuelle sur LinkedIn Sales Navigator ou Indeed avec tes filtres.
2. Export / copier-coller des résultats dans un CSV (colonnes : `company, title, url, location, posted_at, contact_hr, notes`).
3. Placer le CSV dans `data/imports/`.
4. Lancer :

```bash
python -m scraper.cli run --source csv_import
```

Le fichier est déplacé vers `data/imports/processed/` une fois ingéré.

### 5. Scan des pages carrière d'entreprises ciblées

France Travail/Apec/WTTJ/HelloWork sont des agrégateurs : de nombreuses
scale-ups tech ne publient leurs offres que sur leur propre page carrière.
La source `company_boards` interroge directement les APIs publiques des ATS
(Greenhouse, Lever, Ashby, Workable) pour une liste d'entreprises que tu
configures.

```bash
python -m scraper.cli run --source company_boards --dry-run
```

La liste vit dans `company_boards:` (fin de `config/search_config.yaml`),
pré-remplie avec quelques scale-ups françaises à titre de démarrage — **à
vérifier avant le premier run**, les slugs n'ont pas été testés en conditions
réelles.

**Ajouter une entreprise :**

1. Ouvrir sa page carrière publique, ouvrir les outils dev du navigateur
   (F12) → onglet Réseau, filtrer sur "fetch/XHR".
2. Recharger la page et repérer une requête vers l'un de ces domaines :
   - `boards-api.greenhouse.io/v1/boards/<slug>/jobs` → `provider: greenhouse`
   - `api.lever.co/v0/postings/<slug>` → `provider: lever`
   - `api.ashbyhq.com/posting-api/job-board/<slug>` → `provider: ashby`
   - `apply.workable.com/api/v1/widget/accounts/<slug>` → `provider: workable`
3. Le `<slug>` dans l'URL est l'identifiant à mettre dans `search_config.yaml`.
4. Si aucune de ces requêtes n'apparaît, l'entreprise utilise un ATS non
   supporté (Workday, SAP SuccessFactors, ATS interne...) — laisser de côté
   ou passer par `csv_import`.

Un slug erroné n'interrompt pas le run : la source loggue un warning pour
cette entreprise et continue avec les suivantes.

## Automatisation

```bash
# Ajouter au crontab (macOS/Linux)
crontab -e
# Puis :
0 7 * * * /chemin/absolu/job-search-cdi/automation/run_daily.sh
```

Voir `automation/README.md` pour les détails et une alternative no-code Make.

## Stratégie carrière

Commence par lire dans l'ordre :

1. [docs/07-actions-immediates.md](docs/07-actions-immediates.md) — **à faire aujourd'hui**
2. [docs/01-diagnostic.md](docs/01-diagnostic.md) — SWOT
3. [docs/02-vision-carriere.md](docs/02-vision-carriere.md) — trajectoires
4. [docs/03-plan-action.md](docs/03-plan-action.md) — plan d'action
5. [docs/04-roadmap-avril-juin.md](docs/04-roadmap-avril-juin.md) — roadmap hebdo
6. [docs/05-organisation-notion.md](docs/05-organisation-notion.md) — système perso
7. [docs/06-erreurs-a-eviter.md](docs/06-erreurs-a-eviter.md) — erreurs critiques

## Commandes CLI

```bash
python -m scraper.cli run                          # toutes sources
python -m scraper.cli run --source france_travail  # une source
python -m scraper.cli run --dry-run                # sans écrire
python -m scraper.cli export                       # régénère jobs.xlsx depuis la DB
python -m scraper.cli stats                        # compte par source / statut / score
```

## Principes

- **Pas de scraping LinkedIn/Indeed direct** — ToS + risque de ban. Import CSV à la place.
- **Rate limiting** — 1 req / 2s sur les pages publiques, User-Agent identifiable.
- **`status` et `notes` sont sacrés** — tes saisies manuelles ne sont JAMAIS écrasées par un run.
- **Tout est local** — aucune donnée ne quitte ta machine sauf tes propres candidatures.
