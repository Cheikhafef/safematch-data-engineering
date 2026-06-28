#!/bin/bash

echo "🚀 Démarrage automatique pipeline Safematch..."

# Démarrer le proxy Cloud SQL
~/cloud-sql-proxy --port 5433 safe-5180b:europe-west9:safe-postgres-sandbox &
PROXY_PID=$!

# Attendre que le proxy soit prêt
sleep 5

# Activer l'environnement et lancer le pipeline
cd ~/safematch-pipeline
source venv/bin/activate
python3 main.py

# Arrêter le proxy
kill $PROXY_PID

echo "✅ Pipeline terminé !"
