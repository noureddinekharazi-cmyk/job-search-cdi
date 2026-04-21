# 07 — Actions immédiates

## Aujourd'hui (mardi 21 avril 2026, 2h max)

### Bloc 1 — Repositionnement express (45 min)

- [ ] **LinkedIn headline** (5 min) — remplacer "Digital Marketing Specialist | B2B Growth | CRM & Marketing Automation | Data-Driven Strategy" par :
  > CRM & Marketing Automation Manager | HubSpot · Salesforce · Odoo | Data-Driven B2B Growth | +30% leads qualifiés · +18% ROI
- [ ] **LinkedIn URL custom** (2 min) — `linkedin.com/in/nour-eddine-kharazi` (Settings → Public profile → Edit URL)
- [ ] **LinkedIn About** (15 min) — utiliser le template dans `02-vision-carriere.md`
- [ ] **LinkedIn #OpenToWork** (3 min) — activer en mode "visible aux recruteurs seulement". Paramètres : "CRM Manager, Marketing Automation Manager, Data Marketing Manager, Marketing Ops Manager", "France entière + remote", "CDI", "À partir de septembre 2026"
- [ ] **Photo LinkedIn** (20 min) — vérifier qu'elle est récente, neutre fond clair. Si non → retake à la webcam en fin d'après-midi.

### Bloc 2 — Setup système technique (45 min)

- [ ] **Cloner** ce dépôt localement (déjà fait si tu lis ce fichier, sinon `git clone`)
- [ ] **Créer l'environnement Python** :
  ```bash
  cd job-search-cdi
  python -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
  ```
- [ ] **Créer le compte France Travail développeur** (https://francetravail.io) — validation ~24h mais tu peux lancer la demande maintenant
- [ ] **Copier `.env.example` → `.env`** et remplir `SCRAPER_USER_AGENT` au moins (le reste attend l'activation France Travail)
- [ ] **Test du scraper sur Apec** (pas besoin de clé) :
  ```bash
  python -m scraper.cli run --source apec --dry-run
  ```
- [ ] **Lire** `docs/03-plan-action.md` en entier (15 min)

### Bloc 3 — Amorcer le réseau (30 min)

- [ ] **Lister 10 contacts** dans un fichier `network.md` local : anciens ISCID, anciens Sycon, réseau Dormakaba indirect (ex-collègues déjà partis), 2-3 contacts d'events 2025.
- [ ] **Préparer le message template "café"** :
  > Salut [prénom], j'espère que tu vas bien. Je finis mon MSc à l'INSEEC en septembre et je commence à chercher un CDI en CRM & Marketing Automation Manager, scale-up SaaS B2B idéalement. Si tu as 20 min dans les 2 prochaines semaines pour un café ou une visio, je prends — j'aimerais ton retour sur le marché et te demander si tu vois passer des postes dans ton réseau. Merci d'avance !
- [ ] **Envoyer 3 messages** ce soir. Pas 10. Trois qualité.

---

## Demain (mercredi 22 avril 2026)

- [ ] CV v2 FR — 1h30 (titre + résumé + compétences réordonnées + bullet points Dormakaba en mode CRM/Automation)
- [ ] CV v2 EN — 1h (traduction + adaptation)
- [ ] Inscription à **HubSpot Academy** — démarrer "Marketing Software Certification" (quiz 60 questions, 1h)

---

## D'ici dimanche 26 avril (J+5)

- [ ] LinkedIn Featured section avec 3 items : MSc INSEEC, Dormakaba, 1 post (article à écrire si tu n'as rien à republier)
- [ ] `target_companies.yaml` rempli avec 30 entreprises (cf. `03-plan-action.md`)
- [ ] Scraper opérationnel avec France Travail + Apec (si credentials France Travail reçus) sinon Apec seul
- [ ] Crontab ou launchd configuré pour run 07h00
- [ ] Certification HubSpot Marketing Software obtenue

---

## D'ici dimanche 3 mai (J+12, fin S2)

- [ ] 2 certifs HubSpot obtenues (Marketing Software + Email Marketing)
- [ ] Case study #1 rédigé + publié sur LinkedIn
- [ ] Base Notion Pipeline créée, au moins 20 offres triées dedans
- [ ] 5 premiers messages café envoyés au réseau, 2 cafés/visios déjà fixés

---

## Stop rules

- **Si au 10 mai tu n'as pas envoyé 8 candidatures** → le vrai bloqueur n'est pas le CV/LinkedIn (déjà fait), c'est la peur de candidater. Solution : fixer un créneau non négociable de 1h / jour en soirée pour candidater, timer de 15 min par candidature, pas de perfection.
- **Si au 24 mai tu n'as aucun entretien** → review urgente : CV (demander feedback à 2 CRM Manager de ton réseau), fit des cibles (peut-être trop haut niveau), qualité des LM.
- **Si au 7 juin tu n'as aucun process avancé** → élargir périmètre : accepter 43-45k, élargir à "Marketing Manager" dans des scale-ups sans équipe CRM dédiée, accepter télétravail 100% même si préférence hybride.

---

## La règle des 30 min

À partir de demain, chaque soir 21h-21h30 : **tu ouvres `data/jobs.xlsx`, tu pré-taggues 2-3 offres pour le lendemain.** 30 min, tous les jours. C'est le seul bloc inviolable.
