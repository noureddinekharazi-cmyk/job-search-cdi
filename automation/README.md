# Automation

Le scraper peut tourner manuellement (`python -m scraper.cli run`) ou être **planifié** pour tourner chaque matin en tâche de fond. Deux options :

1. **Cron (Linux) / launchd (macOS)** — locale, gratuite, zéro dépendance externe. Recommandée si ton ordi est allumé le matin.
2. **Alternative no-code** (voir `make_blueprint.md`) — à utiliser si ton poste n'est pas allumé à heure fixe.

---

## Option 1 — Cron (Linux & macOS)

### Pré-requis

L'environnement doit être prêt :

```bash
cd /chemin/vers/job-search-cdi
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# éditer .env pour ajouter les credentials France Travail
```

### Installation du cron

Édite ton crontab :

```bash
crontab -e
```

Ajoute une ligne pour lancer le script **tous les jours à 07h00** (ou les jours ouvrés seulement, voir variantes) :

```
# Tous les jours à 07h00
0 7 * * * /chemin/absolu/job-search-cdi/automation/run_daily.sh

# Lundi → vendredi uniquement
0 7 * * 1-5 /chemin/absolu/job-search-cdi/automation/run_daily.sh
```

Remplace `/chemin/absolu/job-search-cdi` par le chemin réel (ex : `/Users/nour/projects/job-search-cdi`).

### Vérifier que ça tourne

Après un premier run, un fichier `automation/logs/YYYY-MM-DD.log` doit apparaître. Pour tester sans attendre 7h du matin :

```bash
./automation/run_daily.sh
cat automation/logs/$(date +%Y-%m-%d).log
```

### Pourquoi cette heure ?

- **07h00** = les scale-ups françaises poussent leurs offres la veille soir ou tôt le matin. À 07h30 tu as une liste fraîche.
- **10 min de revue matinale** (`jobs.xlsx` → pré-tagger `à_candidater`) avant de commencer ta journée Dormakaba.

---

## Option 2 — launchd (macOS natif, alternative à cron)

Sur macOS récent, `cron` fonctionne mais **launchd** est plus fiable (tourne même si la machine était en veille à l'heure prévue, rattrape au réveil).

Crée `~/Library/LaunchAgents/com.nour.jobsearch.plist` :

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.nour.jobsearch</string>
  <key>ProgramArguments</key>
  <array>
    <string>/chemin/absolu/job-search-cdi/automation/run_daily.sh</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Hour</key><integer>7</integer>
    <key>Minute</key><integer>0</integer>
  </dict>
  <key>StandardOutPath</key><string>/tmp/jobsearch.out</string>
  <key>StandardErrorPath</key><string>/tmp/jobsearch.err</string>
</dict>
</plist>
```

Active :

```bash
launchctl load ~/Library/LaunchAgents/com.nour.jobsearch.plist
```

Force un run manuel de test :

```bash
launchctl start com.nour.jobsearch
```

---

## Troubleshooting

### "FRANCE_TRAVAIL_CLIENT_ID manquant"

Le cron n'hérite pas de ton environnement shell. **Solution** : le script `run_daily.sh` charge déjà `.env` automatiquement. Vérifie que `.env` existe et contient bien les variables.

### "command not found: python"

Le cron a un PATH minimaliste. Le script utilise `.venv/bin/python` donc pas de problème tant que le venv est créé au bon endroit (`job-search-cdi/.venv/`).

### Les logs sont vides

Vérifie les permissions de `automation/logs/` (doit être writable par ton user). Teste manuellement : `./automation/run_daily.sh` depuis le terminal.

### Rate limit sur WTTJ / HelloWork

Le scraper respecte 2 secondes entre requêtes. Si tu vois des `429 Too Many Requests`, augmente le délai dans `scraper/sources/welcome_to_jungle.py` et `scraper/sources/hellowork.py` (variable `time.sleep(2.0)`).

### France Travail retourne 401

Token expiré ou credentials invalides. Vérifie sur https://francetravail.io que ton application est bien abonnée à "Offres d'emploi v2" et que les credentials dans `.env` sont à jour.

---

## Nettoyage périodique

Les logs s'accumulent. Une fois par semaine, supprime ceux de plus de 14 jours :

```bash
find automation/logs -name "*.log" -mtime +14 -delete
```

À ajouter dans ton cron hebdo optionnel :

```
0 8 * * 0 find /chemin/absolu/job-search-cdi/automation/logs -name "*.log" -mtime +14 -delete
```
