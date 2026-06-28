# tests/validate_scores.py
"""
Script de validation automatique des scores
Compare : scores data (JSON) ↔ scores API backend
Mapping ID → prénom automatique depuis la base PostgreSQL
"""
import json
import math
import sys

# ─────────────────────────────
# CONFIG
# ─────────────────────────────
DATASET_FILE = "tests/dataset_test_mvp.json"
API_URL      = "https://backend-test-991512440375.europe-west9.run.app/api/match/compatibilities"
ECART_MAX    = 0.5   # écart toléré (arrondi différent possible entre data et API)
CURRENT_USER = "SmokeUser1"  # user connecté en mock-auth

# ─────────────────────────────
# MAPPING ID → PRÉNOM (automatique depuis la base)
# ─────────────────────────────
def get_id_to_name():
    """Récupère automatiquement le mapping id → prénom depuis PostgreSQL"""
    sys.path.insert(0, '/home/cheik/safematch-pipeline/data')
    try:
        from extract.postgres import get_engine
        import pandas as pd
        engine = get_engine()
        df = pd.read_sql("SELECT id, first_name FROM users ORDER BY id", engine)
        mapping = dict(zip(df['id'], df['first_name']))
        print(f"✅ Mapping récupéré : {len(mapping)} utilisateurs")
        return mapping
    except Exception as e:
        print(f"⚠️  Impossible de récupérer le mapping depuis la base : {e}")
        print("   → Utilisation du mapping par défaut")
        return {
            1: "SmokeUser1", 2: "SmokeUser2",
            3: "Léa",        4: "Thomas",
            5: "Camille",    6: "Julien",
            7: "Sophie",     8: "Maxime",
            9: "Inès",      10: "Antoine",
            11: "Clara",    12: "Romain",
            13: "SmokeUser3", 14: "SmokeUser4"
        }

# ─────────────────────────────
# CALCUL SCORE CÔTÉ DATA
# ─────────────────────────────
def calculate_score(va, vb):
    distance     = math.sqrt(sum((a-b)**2 for a,b in zip(va,vb)))
    distance_max = math.sqrt(len(va) * 9)
    return round((1 - distance/distance_max) * 100, 2)

# ─────────────────────────────
# VALIDATION SCORES DATA
# ─────────────────────────────
def validate_data_scores():
    print("\n" + "=" * 55)
    print("🔍 VALIDATION SCORES — CÔTÉ DATA")
    print("=" * 55)

    with open(DATASET_FILE, encoding='utf-8') as f:
        dataset = json.load(f)

    vectors  = dataset['vectors']
    expected = dataset['scores_attendus']

    ok     = 0
    errors = []

    for s in expected:
        va         = vectors[s['user_a']]
        vb         = vectors[s['user_b']]
        score_calc = calculate_score(va, vb)
        ecart      = abs(score_calc - s['score'])

        if ecart <= ECART_MAX:
            ok += 1
        else:
            errors.append({
                'paire'  : f"{s['user_a']} ↔ {s['user_b']}",
                'attendu': s['score'],
                'calcule': score_calc,
                'ecart'  : ecart
            })

    print(f"✅ Scores valides    : {ok}/{len(expected)}")
    if errors:
        print(f"❌ Erreurs détectées : {len(errors)}")
        for e in errors:
            print(f"   {e['paire']} : attendu {e['attendu']} / calculé {e['calcule']} (écart {e['ecart']})")
    else:
        print("✅ Tous les scores sont cohérents !")

    return len(errors) == 0

# ─────────────────────────────
# APPEL API BACKEND
# ─────────────────────────────
def call_api():
    import requests
    headers = {"Authorization": "Bearer test"}
    try:
        response = requests.get(API_URL, headers=headers)
        print(f"Status : {response.status_code}")
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ Erreur API : {response.status_code}")
            print(response.text)
            return []
    except Exception as e:
        print(f"❌ Connexion impossible : {e}")
        return []

# ─────────────────────────────
# VALIDATION SCORES DATA ↔ API
# ─────────────────────────────
def validate_api_scores(api_results):
    print("\n" + "=" * 55)
    print("🔍 VALIDATION SCORES — DATA ↔ API BACKEND")
    print("=" * 55)

    # Mapping automatique depuis la base
    ID_TO_NAME = get_id_to_name()

    with open(DATASET_FILE, encoding='utf-8') as f:
        dataset = json.load(f)

    vectors = dataset['vectors']
    ok      = 0
    errors  = []
    skipped = 0

    print(f"📊 {len(api_results)} paires retournées par l'API\n")

    for result in api_results:
        candidate_id   = result.get('candidateId')
        score_api      = result.get('score')
        candidate_name = ID_TO_NAME.get(candidate_id, f"id={candidate_id}")

        if score_api is None:
            continue

        # Comparaison exacte si les 2 vecteurs sont dans le dataset
        if CURRENT_USER in vectors and candidate_name in vectors:
            va         = vectors[CURRENT_USER]
            vb         = vectors[candidate_name]
            score_data = calculate_score(va, vb)
            ecart      = abs(score_api - score_data)

            if ecart <= ECART_MAX:
                ok += 1
                print(f"✅ {CURRENT_USER} ↔ {candidate_name} : API={score_api}% / Data={score_data}% (écart={ecart})")
            else:
                errors.append({
                    'paire'     : f"{CURRENT_USER} ↔ {candidate_name}",
                    'score_api' : score_api,
                    'score_data': score_data,
                    'ecart'     : ecart
                })
                print(f"❌ {CURRENT_USER} ↔ {candidate_name} : API={score_api}% / Data={score_data}% (écart={ecart})")
        else:
            # User pas dans le dataset fictif → on vérifie juste la plage 0-100
            skipped += 1
            if 0 <= score_api <= 100:
                ok += 1
                print(f"✅ {CURRENT_USER} ↔ {candidate_name} : API={score_api}% (hors dataset fictif, plage OK)")
            else:
                errors.append({'paire': f"{CURRENT_USER} ↔ {candidate_name}", 'score_api': score_api})
                print(f"❌ {CURRENT_USER} ↔ {candidate_name} : score={score_api}% hors plage !")

    print(f"\n📊 Résultat : {ok} OK / {len(errors)} erreurs")
    if skipped > 0:
        print(f"ℹ️  {skipped} paires hors dataset fictif (validation plage uniquement)")

    if errors:
        print("\n🚨 Écarts à corriger :")
        for e in errors:
            print(f"   {e['paire']} : API={e.get('score_api')}% / Data={e.get('score_data', '?')}%")
    else:
        print("✅ Alignement data ↔ backend confirmé !")

    return len(errors) == 0


# ─────────────────────────────
# MAIN
# ─────────────────────────────
if __name__ == "__main__":

    # 1. Valider les scores côté data
    data_ok = validate_data_scores()

    # 2. Appel API backend-test
    api_results = call_api()

    # Sécurité — bloquer si API vide
    if not api_results:
        print("\n" + "!" * 55)
        print("🚨 API vide — vérifier le token ou la connexion")
        print("!" * 55)
        sys.exit(1)

    # 3. Validation data ↔ API
    api_ok = validate_api_scores(api_results)

    # 4. Résultat final
    print("\n" + "=" * 55)
    if data_ok and api_ok:
        print("🎉 VALIDATION COMPLÈTE — MVP prêt pour les tests !")
    else:
        print("🚨 VALIDATION ÉCHOUÉE — corriger les écarts avant le 14 juin")
    print("=" * 55)