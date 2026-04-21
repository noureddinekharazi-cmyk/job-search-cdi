# 05 — Organisation personnelle : Notion + Excel

Deux systèmes complémentaires. L'Excel généré par le scraper est la **source fraîche** (pipeline quotidien), Notion est la **couche décisionnelle** (cibles, contacts, préparation entretiens).

---

## Option A — Notion (recommandée)

### Structure : 4 bases liées

#### Base 1 · Pipeline candidatures

Import / sync depuis `data/jobs.xlsx` (via Notion importer manuel hebdo, ou API Notion si tu pousses l'intégration).

**Colonnes** :
- `Entreprise` (texte)
- `Poste` (texte)
- `Source` (select : France Travail / Apec / WTTJ / HelloWork / LinkedIn / Indeed / Referral / Direct)
- `Score` (number 0-100)
- `Statut` (select : nouveau → à_candidater → candidaté → entretien_rh → entretien_tech → final → offre → refusé → ignoré)
- `Date candidature`
- `Prochaine action` (date)
- `URL offre`
- `Contact RH` (relation vers base Contacts)
- `Entreprise cible` (relation vers base Entreprises)
- `Notes`

**Vues** :
- **Kanban par statut** — vue principale, drag-and-drop
- **Calendrier** — "Prochaine action" → qu'est-ce que j'ai à faire cette semaine
- **Tableau filtré "Cette semaine"** — statut ≠ refusé, date candidature ≥ lundi
- **Tableau filtré "En attente de relance"** — statut = candidaté, date candidature ≤ J-7

#### Base 2 · Entreprises cibles

Liste statique des 30-50 entreprises cœur de cible (vois `03-plan-action.md`).

**Colonnes** :
- `Nom`
- `Catégorie` (select : Scale-up série B, Série C, Grand groupe, Scale-up régionale)
- `Secteur` (select : SaaS B2B, Fintech, HR Tech, Retail tech, Industrie, Luxe, etc.)
- `HQ` (ville)
- `Effectif`
- `Stack supposée` (multi-select : HubSpot, Salesforce, Odoo, Marketo, Braze, etc.)
- `Priorité` (select : A / B / C)
- `Pourquoi je les veux` (texte court)
- `Candidatures liées` (relation vers Pipeline)
- `Contacts` (relation vers Contacts)

#### Base 3 · Contacts

Toute personne de ton réseau pertinente pour la recherche.

**Colonnes** :
- `Nom`
- `Entreprise` (relation)
- `Rôle`
- `Source relation` (select : ISCID alumni, INSEEC, Sycon, Dormakaba, LinkedIn cold, Event)
- `Statut relation` (select : Contact chaud / Contact tiède / Contact froid)
- `Dernière interaction` (date)
- `Prochaine interaction prévue` (date)
- `Notes`

#### Base 4 · Prep entretiens

Une page par entreprise que tu rencontres.

**Template** :
- Pitch entreprise (3 lignes)
- Stack tech supposée
- Pourquoi je les intéresse (3 points)
- Pourquoi ils m'intéressent (3 points)
- 3 questions intelligentes à leur poser
- 2 case stories STAR préparés
- Salaire benchmark

### Automations Notion utiles

1. **Quand `Statut` = candidaté** → set `Prochaine action` = date candidature + 7j (relance)
2. **Quand `Statut` = entretien_rh** → notif email J-1 + créer page Prep entretien
3. **Quand `Statut` = offre** → notif email + créer page "Décision offre X"

---

## Option B — Excel (fallback rapide)

Si tu ne veux pas maintenir Notion, tu peux tout faire dans **un seul fichier Excel** `job-search-tracker.xlsx` avec 4 onglets :

### Onglet 1 · `pipeline` (auto-généré par scraper)

Le fichier `data/jobs.xlsx` fait déjà le job. Colonnes = voir spec du scraper.

### Onglet 2 · `entreprises_cibles`

| Nom | Priorité | HQ | Stack | Pourquoi |
|---|---|---|---|---|
| Pennylane | A | Paris | HubSpot, Salesforce | Scale-up fintech B2B, série C, stack propre |
| … | | | | |

### Onglet 3 · `contacts`

| Nom | Entreprise | Rôle | Source | Dernière interaction | Prochaine |
|---|---|---|---|---|---|
| | | | | | |

### Onglet 4 · `kpi`

| Semaine | Candidatures | Relances | InMails | 1er tours | Techniques | Finaux | Offres |
|---|---|---|---|---|---|---|---|
| S3 | 8 | 0 | 5 | 0 | 0 | 0 | 0 |

---

## Ritualisation hebdomadaire

**Dimanche soir (30 min) — setup semaine** :
1. Revue KPI semaine passée
2. Revue Kanban : quelles candidatures ont avancé, lesquelles sont bloquées
3. Planification 8 candidatures prioritaires S+1
4. 3 contacts à relancer

**Lundi-vendredi 07h15 (10 min) — revue pipeline** :
1. Ouvrir `data/jobs.xlsx`
2. Parcourir les 5-10 nouvelles offres du jour
3. Tagger 2-3 en `à_candidater`, archiver le reste

**Lundi-vendredi 19h-20h (60 min) — execution** :
1. 2 candidatures (CV adapté + LM + InMail)
2. 1 relance J+7 si applicable

**Vendredi 18h (15 min) — mise à jour KPI** : remplir la ligne `semaine courante` dans l'onglet `kpi`.

---

## Règles d'hygiène

1. Chaque offre doit avoir un `Statut` — pas de ligne orpheline.
2. Toute candidature = une ligne Pipeline + une relation vers une ligne Entreprise (même si tu crées l'entrée Entreprise à la volée).
3. Zéro candidature via le bouton "postuler rapidement" sans passer par Notion/Excel d'abord (sinon tu perds le fil).
4. Un rejet = on note le motif (`Notes` de la ligne Pipeline) + on garde le contact RH (base Contacts) pour une candidature ultérieure. Ne jamais supprimer.
