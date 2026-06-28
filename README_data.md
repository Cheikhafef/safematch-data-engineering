# 🚀 Safematch — Infrastructure Data Engineering <br>
**Pipelines ETL · BigQuery · QA/E2E · Monitoring · ML-Ready** <br>

**Auteur :** Cheikh Afef (Data Ingénieur — Stage mai-juin 2026) <br>
**Stack :** Python 3.12 · PostgreSQL · BigQuery · Streamlit · Docker · GCP <br>

---

## 📐 Architecture Globale <br>

```mermaid
flowchart TD
    A[📱 App Mobile Firebase] --> B[🗄️ PostgreSQL Cloud SQL GCP]
    B --> |Cloud SQL Auth Proxy| C[⚙️ Pipeline ETL Python]

    C --> C1[Extract\npostgres.py]
    C --> C2[Transform\nusers · invitations · vectors]
    C --> C3[Feature Engineering\nUser Vectors · Scoring]

    C1 --> D[📊 BigQuery\n11 tables]
    C2 --> D
    C3 --> D

    D --> E[🧠 Analytics Layer\n9 modules]
    E --> E1[funnel · retention · metrics]
    E --> E2[trust_score · churn · alerts]
    E --> E3[compatibility_analytics\n13 modules ML]
    E --> E4[kpis_business]

    D --> F[📈 Streamlit Dashboard\n13 pages]
    E --> F

    G[⚡ Cloud Scheduler\nLundi 8h] --> C
    H[🐳 Docker] --> C
    I[🧪 Tests Qualité\n0 erreur] --> C
    J[🚨 Alertes\n8 règles] --> F
    K[📋 Dataset Validation\nJSON auto-généré] --> C
    L[📋 Matrice E2E\n6/8 validées] --> C

    style A fill:#FF6B9D,color:#fff
    style B fill:#845EC2,color:#fff
    style C fill:#C8956C,color:#fff
    style D fill:#4B4453,color:#fff
    style E fill:#00C9A7,color:#fff
    style F fill:#8B4513,color:#fff
    style G fill:#F9A825,color:#fff
    style H fill:#1E88E5,color:#fff
    style I fill:#43A047,color:#fff
    style J fill:#E53935,color:#fff
    style K fill:#6D4C41,color:#fff
    style L fill:#0288D1,color:#fff
```

---

## 🔁 Flow ML — Moteur de Compatibilité <br>

```mermaid
flowchart LR
    A[👤 User] --> B[📝 Questionnaire]
    B --> C[🔢 Feature Vector]
    C --> D[🤖 Compatibility Score]
    D --> E[💘 Invitation]
    E --> F[🤝 Match]
    F --> G[💬 Message]
    C --> H[🧠 ML Training Dataset]
    H --> I[📐 Brier · F1 · Precision]
    I --> J[📡 Drift Monitoring v1.0.0]
```

---

## 📁 Structure du projet <br>

```
safematch-pipeline/
├── main.py                         ← Pipeline ETL principal
├── dashboard.py                    ← Dashboard Streamlit 13 pages
├── Dockerfile                      ← Containerisation Docker
├── docker-compose.yml
├── run_pipeline.sh                 ← Script automatisation
├── DOCUMENTATION_TECHNIQUE.md      ← Doc architecture globale
│
├── extract/
│   └── postgres.py                 ← Extraction 9 tables PostgreSQL
│
├── transform/
│   ├── users.py                    ← Age calculé, profile_complete
│   ├── invitations.py              ← is_expired, has_message
│   ├── matches.py                  ← match_age_days
│   └── vectors.py                  ← Vecteurs + scoring euclidien
│
├── load/
│   └── bigquery.py                 ← Chargement BigQuery
│
├── analysis/
│   ├── funnel.py                   ← Funnel 7 étapes
│   ├── retention.py                ← Rétention J7/J14/J30
│   ├── metrics.py                  ← Métriques produit MVP
│   ├── alerts.py                   ← 8 alertes production-grade
│   ├── heatmap.py                  ← Matrice compatibilité
│   ├── trust_score.py              ← Trust Score fiabilité ← NEW
│   ├── churn_prediction.py         ← Prédiction churn ← NEW
│   ├── compatibility_analytics.py  ← Moteur ML 13 modules
│   └── kpis_business.py            ← KPIs business démo finale
├── generate_validation_dataset.py  ← Dataset validation auto
└── tests/
    ├── quality_checks.py           ← Fonctions tests qualité
    ├── run_tests.py                ← Rapport qualité complet
    ├── dataset_test_mvp.json       ← 10 users fictifs, 45 paires de scores ← NEW
    ├── events_tracking_mvp.json    ← 10 événements MVP à tracker ← NEW
    ├── mcp_scenarios_mvp.json      ← 8 scénarios MCP (validés 8/8) ← NEW
    ├── matrice_e2e_flutter.json    ← Matrice E2E Flutter vivante (v3.5) ← NEW
    └── controle_coherence.sql      ← Script contrôle cohérence quotidien ← NEW
```

---

## 🗄️ BigQuery — 11 tables <br>

| Table                | Lignes | Description                 |
|----------------------|--------|-----------------------------|
| users                | 15     | Profils utilisateurs        |
| invitations          | 13     | Invitations générées        |
| matches              | 5      | Matchs créés                |
| questions            | 21     | Questions questionnaire     |
| questionnaires       | 52     | Sessions questionnaire      |
| answers              | 304    | Réponses utilisateurs       |
| user_vectors         | 4      | Vecteurs compatibilité      |
| compatibility_scores | 6      | Scores entre users          |
| reports              | 0      | Signalements sécurité       |
| trust_scores         | 15     | Fiabilité utilisateur ← NEW |
| churn_scores         | 15     | Risque de churn ← NEW       |

---

## 📊 Dashboard Streamlit — 13 pages <br>

| Page             | Contenu                                    |
|------------------|--------------------------------------------|
| 🏠 Vue générale  | KPIs + Alertes + Monitoring + Versioning   |
| 👥 Utilisateurs  | Répartition genre, distribution âges       |
| 💘 Matching      | Statut invitations, détail matches         |
| 🤖 Compatibilité | Scores par paire, tableau complet          |
| ❓ Questions     | Questionnaire par type de relation         |
| 📊 Funnel        | Parcours 7 étapes + Rétention J7/J14/J30   |
| 🔥 Heatmap       | Matrice de compatibilité visuelle          |
| 🛡️ Sécurité      | Signalements et modération                 |
| 📈 Métriques     | KPIs produit MVP                           |
| 💼 KPIs Business | Score MVP 86/100 + Narration démo          |
| 🛡️ Trust Score   | Fiabilité par utilisateur ← NEW            |
| 📉 Churn         | Prédiction risque de départ ← NEW          |
| 🎮 Interactif    | Radar · Simulation Matching · Alertes Live |

---

## 🔬 Scripts Analytics — 8 modules <br>

```bash
# Funnel utilisateur (7 étapes)
python3 analysis/funnel.py

# Rétention J7 / J14 / J30
python3 analysis/retention.py

# Métriques produit MVP
python3 analysis/metrics.py

# Alertes data production-grade (8 alertes)
python3 analysis/alerts.py

# Heatmap compatibilité
python3 analysis/heatmap.py

# Trust Score fiabilité utilisateur
python3 analysis/trust_score.py

# Prédiction de churn
python3 analysis/churn_prediction.py

# Moteur ML complet (13 modules)
python3 analysis/compatibility_analytics.py

# KPIs business démo finale
python3 analysis/kpis_business.py
```

---

## 🤖 Algorithme de Scoring <br>

```python
# MVP V1 — 7 questions obligatoires, triées par order_index
vector = [score_q1, score_q2, score_q3, score_q4, score_q5, score_q6, score_q7]
# Distance euclidienne
distance = √(Σ(a_i - b_i)²)
distance_max = √(N × 3²)

# Score normalisé 0-100%
score = (1 - distance / distance_max) × 100

# Règle : même type de relation uniquement
# serious ↔ serious / friendly ↔ friendly / light ↔ light
```

---

## 🛡️ Trust Score — Fiabilité utilisateur <br>

Score de confiance basé sur 5 critères (20 pts chacun) :

| Critère                              | Points |
|--------------------------------------|--------|
| Profil complet                       | 20 pts |
| Questionnaire complété (≥3 sessions) | 20 pts |
| Taux de réponse aux invitations      | 20 pts |
| Aucun signalement reçu               | 20 pts |
| Activité matching (match créé)       | 20 pts |

```
🟢 Très fiable  : ≥ 80/100
🟡 Fiable       : ≥ 60/100
🟠 Modéré       : ≥ 40/100
🔴 Risqué       : < 40/100
```

---

## 📉 Prédiction de Churn <br>

Signaux de risque de départ :

| Signal                                 | Poids   |
|----------------------------------------|---------|
| Jamais commencé le questionnaire       | +30 pts |
| Profil incomplet                       | +25 pts |
| Aucune invitation reçue                | +25 pts |
| Questionnaire commencé jamais complété | +20 pts |
| Aucun match créé                       | +20 pts |
| Toutes invitations ignorées            | +15 pts |

```
🔴 Churn imminent : ≥ 70 → profils très engageants en priorité
🟠 Risque modéré  : ≥ 40 → améliorer les suggestions
🟡 Faible risque  : ≥ 20 → surveiller l'activité
🟢 Actif          :  < 20 → continuer normalement
```

---

## 🚨 Alertes data — 8 alertes production-grade <br>

```python
THRESHOLDS = {
    "acceptance_rate"    : 30,   # % min acceptation
    "report_rate"        : 20,   # % max signalements
    "match_drop"         : 0.5,  # chute 50% sur 7j
    "report_spike"       : 1.0,  # +100% reports
    "min_previous_volume": 5,
    "min_invitations_7j" : 10,
    "min_users_for_match": 50
}
# 0 → erreurs pipeline (critique)
# 1 → taux acceptation faible
# 2 → pas de match récent
# 3 → absence activité
# 4 → taux reports élevé
# 5 → chute brutale matchs (trend)
# 6 → spike reports (trend)
# 7 → incohérence métier
# Score santé = 100 - (nb_alertes × 10)
```

---

## 🧠 Moteur ML — Compatibility Analytics (13 modules) <br>

| Layer    | Module                    | Description                  |
|----------|---------------------------|------------------------------|
| Feature  | historize_scores          | Snapshots avec model_version |
| Feature  | analyze_vector_evolution  | Delta entre sessions         |
| Event    | build_interaction_events  | Table events ML              |
| Label    | build_ml_labels           | Success/failure              |
| Training | build_training_dataset    | Dataset ML-ready             |
| Eval     | analyze_score_calibration | Brier Score                  |
| Ethics   | analyze_bias              | Biais genre/âge              |
| Quality  | analyze_vector_consistency| Anomalies vecteurs           |
| Funnel   | analyze_engagement_funnel | 8 étapes engagement          |
| ML Eval  | evaluate_model            | F1/Precision/Recall          |
| Monitor  | monitor_drift             | Drift scores                 |
| Version  | compare_model_versions    | v1.0.0 vs v1.1.0             |

---

## 🏆 KPIs Business MVP <br>

| KPI                 | Valeur  | Cible     |
|---------------------|---------|-----------|
| Onboarding          | 100%    | ≥ 90%     |
| Engagement          | 50%     | ≥ 60%     |
| Taux acceptation    | 33%     | ≥ 30% ✅  |
| Score compatibilité | 87.40%  | ≥ 80% ✅  |
| Match Quality Index | 100/100 | ≥ 80 ✅   |
| Ghosting            | 0%      | ≤ 30% ✅  |
| Signalements        | 0       | = 0 ✅    |
| Score MVP global    | 86/100  | ≥ 80 ✅   |
| Trust Score moyen   | 55/100  | ≥ 70      |

---

## 🧪 Tests Qualité <br>

```bash
python3 tests/run_tests.py
```

Vérifie automatiquement :
- Doublons dans toutes les tables
- Valeurs manquantes obligatoires
- Scores invalides (hors 1-4)
- Tables vides anormales
- Taux de complétion questionnaire
- Reports prêts

**Résultat actuel : 0 erreur ✅**

---

## 📋 Validation QA / E2E Flutter ← NEW <br>

### dataset_test_mvp.json
10 users fictifs (Léa, Thomas, Camille, Julien, Sophie, Maxime, Inès, Antoine, Clara, Romain) avec vecteurs et 45 paires de scores précalculés. Référence pour valider l'algorithme scoring data vs API.

### events_tracking_mvp.json
10 événements MVP à tracker (inscription → profil → géoloc → questionnaire → invitation → accept/decline → match → conversation → premier message).

### mcp_scenarios_mvp.json
8 scénarios S01-S08 testant le parcours complet côté données. **Tous validés en base : 8/8 ✅**

### matrice_e2e_flutter.json
Matrice de validation E2E Flutter vivante, mise à jour quotidiennement. État final v3.5 :

| ID  | Étape              | Statut       | Vérifié en base                     |
|-----|--------------------|--------------|--------------------------------------|
| E01 | Inscription OTP    | ✅ Validé    | user id=15, vrai firebase_uid        |
| E02 | Création profil    | ⏳ En cours  | test mock OK, vrai user en attente   |
| E03 | Préférences        | ⏳ En cours  | test mock OK, vrai user en attente   |
| E04 | Questionnaire      | ✅ Validé    | 52 questionnaires, vecteurs générés  |
| E05 | Invitations        | ✅ Validé    | 13 invitations en base               |
| E06 | Acceptation        | ✅ Validé    | 4 ACCEPTED, 5 matches, scheduler OK  |
| E07 | Refus              | ✅ Validé    | 6 DECLINED, profil ne réapparaît pas |
| E08 | Premier message    | ✅ Validé    | 4 messages, matches passés ACTIVE    |

**9 anomalies documentées (A01-A09), 6 résolues**

### controle_coherence.sql
Script SQL lancé chaque matin pour le suivi quotidien. Vérifie :
- Vue globale (users, profils, préférences, questionnaires, invitations, matches, messages)
- Profil vrai user Firebase (E02/E03)
- Doublons questionnaires et questionnaires sans vecteur
- Self-match, matchs sans invitation, matchs ACTIVE sans message
- Scores des matchs créés
- Vecteurs plats ou peu discriminants
- Users sans proposition malgré profils compatibles

```bash
PGPASSWORD='Safe-each-other2' psql -h 127.0.0.1 -p 5433 \
  -U safe_app_user -d safematch_db \
  -f tests/controle_coherence.sql
```

---

## 🐳 Docker <br>

```bash
# Build
docker build -t safematch-pipeline .

# Run pipeline
docker run --env-file .env \
  -v ~/.config/gcloud:/root/.config/gcloud \
  safematch-pipeline

# Run dashboard
docker run --env-file .env \
  -v ~/.config/gcloud:/root/.config/gcloud \
  -p 8501:8501 safematch-pipeline \
  streamlit run dashboard.py --server.address 0.0.0.0
```

---

## 🚀 Lancer le projet complet <br>

```bash
# Terminal 1 — Proxy Cloud SQL
cd ~
./cloud-sql-proxy --port 5433 --address 0.0.0.0 \
  safe-5180b:europe-west9:safe-postgres-sandbox

# Terminal 2 — Pipeline + Analytics
cd ~/safematch-pipeline/data
source ~/safematch-pipeline/venv/bin/activate

# Pipeline ETL
python3 main.py

# Tests qualité
python3 tests/run_tests.py

# Contrôle cohérence quotidien
PGPASSWORD='Safe-each-other2' psql -h 127.0.0.1 -p 5433 \
  -U safe_app_user -d safematch_db \
  -f tests/controle_coherence.sql

# Trust Score + Churn
python3 analysis/trust_score.py
python3 analysis/churn_prediction.py

# KPIs business
python3 analysis/kpis_business.py

# Dashboard
~/.local/bin/streamlit run dashboard.py
# → http://localhost:8501
```

---

## ⚙️ Automatisation Cloud Scheduler <br>

```
Projet   : safe-5180b
Job      : safematch-etl-weekly
Schedule : 0 8 * * 1 (lundi 8h)
Timezone : Europe/Paris
Location : europe-west1
State    : ENABLED
```

---

## ⚙️ Configuration <br>

```bash
# .env
DB_HOST=127.0.0.1
DB_PORT=5433
DB_NAME=safematch_db
DB_USER=safe_app_user
DB_PASSWORD=***
GCP_PROJECT=safe-5180b
```

---

## 🔗 Dépendances

```
pandas==2.3.3
sqlalchemy==2.0.49
psycopg2-binary==2.9.12
google-cloud-bigquery==3.41.0
pandas-gbq==0.35.0
db-dtypes==1.6.0
python-dotenv==1.2.2
streamlit
plotly
kaleido
```

```bash
pip install -r requirements.txt
```