# generate_validation_dataset.py
"""
Génère automatiquement le dataset de validation
depuis la base PostgreSQL
"""
import sys, json, math
sys.path.append('/home/cheik/safematch-pipeline')

from extract.postgres import (
    extract_users, extract_questionnaires, extract_answers
)
from transform.users import transform_users
from transform.vectors import build_vector_from_answers, calculate_compatibility

def generate_validation_dataset():
    print("🔄 Génération du dataset de validation...")

    # Extraction
    df_users          = transform_users(extract_users())
    df_questionnaires = extract_questionnaires()
    df_answers        = extract_answers()

    # Vecteurs
    df_vectors = build_vector_from_answers(
        df_users, df_questionnaires, df_answers
    )

    if len(df_vectors) == 0:
        print("⚠️ Pas assez de données")
        return

    # Users
    users = []
    for _, u in df_users.iterrows():
        users.append({
            "user_id"   : int(u['id']),
            "first_name": u['first_name'],
            "gender"    : u['gender']
        })

    # Answers
    answers = []
    for _, row in df_answers.iterrows():
        answers.append({
            "questionnaire_id": int(row['questionnaire_id']),
            "question_id"     : int(row['question_id']),
            "answer_value"    : int(row['answer_value'])
        })

    # Vectors
    vectors = {}
    for _, row in df_vectors.iterrows():
        vectors[row['first_name']] = row['vector']

    # Scores attendus — toutes les paires
    scores = []
    users_list = df_vectors.to_dict('records')
    for i in range(len(users_list)):
        for j in range(i + 1, len(users_list)):
            a = users_list[i]
            b = users_list[j]
            n            = len(a['vector'])
            distance     = round(math.sqrt(sum(
                (x - y)**2 for x, y in zip(a['vector'], b['vector'])
            )), 3)
            distance_max = round(math.sqrt(n * 9), 3)
            score        = round(
                (1 - distance / distance_max) * 100, 2
            )
            scores.append({
                "user_a"       : a['first_name'],
                "user_b"       : b['first_name'],
                "distance"     : distance,
                "distance_max" : distance_max,
                "score_attendu": score
            })

    # Dataset final
    dataset = {
        "description" : "Dataset validation backend/data — MVP V1",
        "nb_users"    : len(users),
        "nb_paires"   : len(scores),
        "mvp_config"  : {
            "n_questions" : 7,
            "order"       : "order_index",
            "valeur_neutre": False,
            "formule"     : "distance euclidienne normalisée 0-100, arrondie 2 décimales"
        },
        "users"          : users,
        "answers"        : answers,
        "vectors"        : vectors,
        "scores_attendus": scores
    }

    # Sauvegarde
    with open('validation_dataset.json', 'w') as f:
        json.dump(dataset, f, indent=2, ensure_ascii=False)

    print(f"✅ Dataset généré : {len(users)} users, {len(scores)} paires")
    print(f"✅ Fichier : validation_dataset.json")
    print(f"\n📊 Scores calculés :")
    for s in scores:
        print(f"   {s['user_a']} ↔ {s['user_b']} : {s['score_attendu']}%")

if __name__ == "__main__":
    generate_validation_dataset()

