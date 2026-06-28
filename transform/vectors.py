# transform/vectors.py
import pandas as pd
import math


def build_user_vector(df_users):
    """
    Vecteur basé sur le profil utilisateur
    Utilisé pour : affichage dashboard uniquement
    NE PAS utiliser pour le scoring MVP
    """
    vectors = []

    for _, user in df_users.iterrows():
        vector = [
            1 if user['gender'] == 'FEMALE' else 2,
            normalize_age(user['age']),
            2 if user['geolocation_enabled'] else 1,
            normalize_age(user['min_age_preference']),
            normalize_age(user['max_age_preference']),
            normalize_distance(user['max_distance_km_preference']),
            1 if user['weekly_invitations_left'] == 3 else 2,
        ]

        vectors.append({
            'user_id'   : user['id'],
            'first_name': user['first_name'],
            'gender'    : user['gender'],
            'vector'    : vector
        })

    df_vectors = pd.DataFrame(vectors)
    print(f"✅ Vecteurs construits : {len(df_vectors)} utilisateurs")
    return df_vectors


def normalize_age(age):
    """Normaliser l'âge en valeur 1-4"""
    if pd.isna(age):
        return 2
    age = int(age)
    if age < 25:   return 1
    elif age < 30: return 2
    elif age < 35: return 3
    else:          return 4


def normalize_distance(distance):
    """Normaliser la distance en valeur 1-3"""
    if pd.isna(distance):
        return 2
    if distance <= 50:   return 1
    elif distance <= 100: return 2
    else:                 return 3


def build_vector_from_answers(df_users, df_questionnaires, df_answers):
    """
    Vecteur basé sur les vraies réponses questionnaire
    MVP V1 : 7 questions obligatoires, triées par order_index
    REFERENCE pour le scoring de compatibilité
    """
    vectors = []
    MVP_N_QUESTIONS = 7

    for _, user in df_users.iterrows():
        user_questionnaires = df_questionnaires[
            df_questionnaires['user_id'] == user['id']
        ]

        if len(user_questionnaires) == 0:
            continue

        questionnaire_id = user_questionnaires.iloc[0]['id']
        relation_type    = user_questionnaires.iloc[0]['relation_type']

        user_answers = df_answers[
            df_answers['questionnaire_id'] == questionnaire_id
        ]

        # Trier par order_index (logique métier)
        if 'order_index' in user_answers.columns:
            user_answers = user_answers.sort_values('order_index')
        else:
            user_answers = user_answers.sort_values('question_id')

        # Forcer n=7 pour MVP
        user_answers = user_answers.head(MVP_N_QUESTIONS)

        # Skip si incomplet (pas de valeur neutre)
        if len(user_answers) < MVP_N_QUESTIONS:
            print(f"⚠️ {user['first_name']} : {len(user_answers)}/{MVP_N_QUESTIONS} réponses — incomplet")
            continue

        vector = user_answers['answer_value'].tolist()

        vectors.append({
            'user_id'      : int(user['id']),
            'first_name'   : user['first_name'],
            'relation_type': relation_type,
            'vector'       : vector,
            'nb_reponses'  : len(vector)
        })

    df_vectors = pd.DataFrame(vectors)
    if len(df_vectors) > 0:
        print(f"✅ Vecteurs construits : {len(df_vectors)} utilisateurs")
        print(df_vectors[['first_name','relation_type','nb_reponses']].to_string(index=False))
    return df_vectors


def calculate_compatibility(vector_a, vector_b):
    """
    Score de compatibilité entre 2 vecteurs
    Distance euclidienne normalisée 0-100
    """
    distance     = math.sqrt(sum((a - b)**2 for a, b in zip(vector_a, vector_b)))
    distance_max = math.sqrt(len(vector_a) * (3**2))
    score        = (1 - distance / distance_max) * 100
    return round(score, 2)


def calculate_all_scores(df_vectors):
    """Calculer les scores entre tous les utilisateurs"""
    scores = []
    users  = df_vectors.to_dict('records')

    for i in range(len(users)):
        for j in range(i + 1, len(users)):
            user_a = users[i]
            user_b = users[j]

            score = calculate_compatibility(
                user_a['vector'],
                user_b['vector']
            )

            scores.append({
                'user_a': user_a['first_name'],
                'user_b': user_b['first_name'],
                'score' : score
            })

    df_scores = pd.DataFrame(scores).sort_values('score', ascending=False)
    print(f"\n📊 Scores de compatibilité :")
    print(df_scores.to_string(index=False))
    return df_scores