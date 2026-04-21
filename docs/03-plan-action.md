# 03 — Plan d'action CDI septembre 2026

**Fenêtre utile** : 21 avril → 15 juillet 2026 (12 semaines actives). Août mort. Septembre = prise de poste.

**Pipeline cible** : 80 candidatures ciblées → 20 entretiens 1er tour → 8 entretiens finaux → **3 offres** → 1 signature avant le 15 juillet.

---

## Les 4 piliers du plan

### Pilier 1 — Repositionnement (semaines 1-2)

Tout le reste échoue si tu pars avec un CV "Digital Marketing Specialist". À faire en premier :

1. **CV v2 FR** renommé `Nour Eddine Kharazi - CRM & Marketing Automation Manager.pdf`
   - Titre : "CRM & Marketing Automation Manager"
   - Sous-titre : "B2B Growth | HubSpot · Salesforce · Odoo | Data-driven Marketing"
   - Résumé réécrit autour du pivot CRM/Automation (pas "Digital Marketing Specialist")
   - Réordonner les compétences : CRM & Automation en 1ère colonne, Data Analytics en 2ème, Growth en 3ème
2. **CV v2 EN** — même fichier en anglais pour les scale-ups et groupes internationaux
3. **LinkedIn** — headline + about + featured section refaits (voir `02-vision-carriere.md`)
4. **URL LinkedIn custom** : `linkedin.com/in/nour-eddine-kharazi` (pas le format par défaut)
5. **Photo pro** — vérifier qu'elle est la même sur CV et LinkedIn

### Pilier 2 — Sourcing ciblé (semaines 2-12)

Le système `scraper/` aggrège 4 sources (France Travail, Apec, WTTJ, HelloWork) + 2 imports CSV (LinkedIn Sales Navigator, Indeed). Objectif quotidien :

- **Lundi-vendredi 07h00** : le cron ingère. À 07h15, tu revois l'Excel 10 minutes. Tu marques 2-3 offres `à_candidater` par jour.
- **Lundi-vendredi 19h-20h** : tu candidates aux offres taggées `à_candidater`. Volume cible : **8 candidatures / semaine**.

Cibles d'entreprises prioritaires (à préciser dans un `config/target_companies.yaml` que tu remplis au fil de l'eau) :

**Scale-ups SaaS B2B série B+ (cœur de cible)** :
Pennylane, Payfit, Spendesk, Qonto, Swan, Alan, Aircall, Lucca, iAdvize, Algolia, Malt, Contentsquare, Mirakl, Doctolib, Ankorstore, BackMarket, Brevo, Dataiku, Mistral AI (growth team).

**Grands groupes français en transfo CRM** :
L'Oréal, LVMH, Schneider Electric, Legrand, Veolia, Engie, BNP Paribas (Marketing Transformation), Axa (CRM one-to-one), Dormakaba (interne), Saint-Gobain, Air Liquide.

**Scale-ups régionales** (moins de candidats, remote souvent accepté) :
- Lyon : Ivalua, Algolux, Clever Cloud
- Bordeaux : Agicap, Hostabee
- Lille : OVHcloud, Adeo (Leroy Merlin tech)
- Nantes : iAdvize, Lengow
- Toulouse : Sigfox, TraceParts

### Pilier 3 — Approche directe (semaines 3-12)

Les offres publiées = 50% du marché. L'autre 50% est caché (pré-lancements, replacements, besoins flous). À activer dès semaine 3 :

1. **LinkedIn Sales Navigator** (tu l'as déjà) :
   - Créer 3 listes de cibles : "Head of Marketing scale-ups SaaS B2B France série B+", "CRM Manager à prévenir qu'il me connaît (ceux qui bougent)", "RH Tech scale-ups France"
   - **5 InMails personnalisés / semaine** → cible personne pertinente (Head of Marketing, VP Growth, CMO) pas RH
2. **Referrals** :
   - Lister sur Notion 30 contacts actuels (anciens d'ISCID, anciens collègues Sycon, réseau Dormakaba)
   - 3 prises de café IRL ou visio / semaine pour signaler ta recherche
3. **Événements** :
   - Inscription **gratuite** à : Saastr Paris, HubSpot User Group Paris, Product Marketing Alliance, French Tech Central événements CRM
   - 1 event / mois minimum

### Pilier 4 — Contenu + case studies (semaines 2-12)

Un candidat sans trace publique est générique. Objectif : 1 case study publié + 1 post LinkedIn / semaine.

1. **Case study #1** (semaine 3) : "Comment j'ai automatisé le scoring des leads B2B chez Dormakaba avec HubSpot + Python et généré +30% de leads qualifiés"
   - Format : article LinkedIn 800 mots + 3 captures d'écran Looker Studio (anonymisées)
   - Diffusion : post LinkedIn + lien depuis le CV + lien depuis About LinkedIn
2. **Case study #2** (semaine 6) : "Audit SEO Sycon : méthode et résultats (+45% trafic organique en 6 mois)"
3. **1 post LinkedIn / semaine** sur un sujet technique précis (format carrousel ou texte). Mets-toi sur le radar des Head of Growth.

---

## Système anti-erreurs

1. **Jamais de candidature générique via bouton "postuler rapidement"** — toujours version CV adaptée + lettre de motivation personnalisée (3 paragraphes, 1 fait concret sur l'entreprise).
2. **Jamais plus de 3 jours sans nouvelle candidature** — rythme = 8/semaine minimum, quitte à garder 3 offres en attente le week-end.
3. **Relance systématique J+7** si pas de réponse — message court sur LinkedIn au recruteur ou à la personne contact.
4. **Préparer les entretiens à l'avance** : 1 page par entreprise avec leur pitch, leur stack CRM supposé, 3 questions intelligentes, 1 case study préparé.

---

## Critères de signature

Ne signe pas tant que tu n'as pas validé ces 5 critères :

1. **Rôle** : CRM / Marketing Automation / Lifecycle / Marketing Ops (pas "Digital Marketing Specialist")
2. **Rémunération** : ≥ 45k€ fixe (objectif 50k, stretch 55k)
3. **Stack** : HubSpot OU Salesforce OU Odoo (idéalement 2/3)
4. **Périmètre** : tu possèdes un sujet, pas seulement exécutant
5. **Manager** : rencontre du N+1 ET d'un pair du futur périmètre

Si tu as 2 offres qui cochent 5/5 : tu peux négocier. Si tu as 1 offre qui coche 4/5 : tu signes quand même si on est après le 1er juillet.

---

## Roadmap hebdomadaire détaillée

Voir `04-roadmap-avril-juin.md`.
