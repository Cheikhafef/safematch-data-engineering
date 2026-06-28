# analysis/decision_engine.py
"""
Decision Engine — Sélection automatique des 3 invitations
Combine : Compatibilité + Trust Score + Churn
"""
import sys
sys.path.append('/home/cheik/safematch-pipeline/data')

import pandas as pd
from extract.postgres import (
    extract_users, extract_invitations,
    extract_questionnaires, extract_answers,
    extract_reports, extract_matches
)
from transform.users import transform_users
from transform.invitations import transform_invitations
from transform.vectors import build_vector_from_answers, calculate_all_scores
from analysis.trust_score import calculate_trust_score
from analysis.churn_prediction import predict_churn

def run_decision_engine():
    """
    Pour chaque utilisateur, sélectionne les 3 meilleurs
    profils à inviter cette semaine
    """
    print("\n" + "=" * 55)
    print("🎯 DECISION ENGINE — SAFEMATCH")
    print("=" * 55)

    # Extraction
    df_users       = transform_users(extract_users())
    df_invitations = transform_invitations(extract_invitations())
    df_q           = extract_questionnaires()
    df_a           = extract_answers()
    df_matches     = extract_matches()

    # Scores de compatibilité
    df_vectors = build_vector_from_answers(df_users, df_q, df_a)
    if len(df_vectors) == 0:
        print("⏳ Pas assez de données")
        return None
    df_scores = calculate_all_scores(df_vectors)

    # Trust Score et Churn
    df_trust = calculate_trust_score()
    df_churn = predict_churn()

    print("\n🎯 SÉLECTION DES 3 MEILLEURS PROFILS")
    print("-" * 55)

    resultats = []

    for _, user in df_users.iterrows():
        nom = user['first_name']
        uid = user['id']

        # Profils déjà invités
        deja_invites = set(
            df_invitations[df_invitations['user_id'] == uid]['candidate_user_id'].tolist()
        )

        # Profils déjà en match
        deja_matches = set()
        if len(df_matches) > 0:
            deja_matches = set(
                df_matches[df_matches['user_id'] == uid]['user2_id'].tolist()
            )

        # Candidats possibles
        candidats = df_scores[
            (df_scores['user_a'] == nom) | (df_scores['user_b'] == nom)
        ].copy()

        if len(candidats) == 0:
            continue

        # Normaliser les noms
        candidats['candidat'] = candidats.apply(
            lambda r: r['user_b'] if r['user_a'] == nom else r['user_a'],
            axis=1
        )

        # Ajouter Trust Score
        trust_map = df_trust.set_index('first_name')['trust_score'].to_dict()
        candidats['trust_score'] = candidats['candidat'].map(trust_map).fillna(50)

        # Ajouter Churn Score (inverse — moins c'est bien)
        churn_map = df_churn.set_index('first_name')['churn_score'].to_dict()
        candidats['churn_score'] = candidats['candidat'].map(churn_map).fillna(50)

        # Score final combiné
        # 60% compatibilité + 30% trust + 10% anti-churn
        candidats['score_final'] = (
            candidats['score']       * 0.60 +
            candidats['trust_score'] * 0.30 +
            (100 - candidats['churn_score']) * 0.10
        ).round(2)

        # Filtrer déjà invités/matchés
        candidats_id = df_users.set_index('first_name')['id'].to_dict()
        candidats = candidats[
            ~candidats['candidat'].map(candidats_id).isin(deja_invites | deja_matches)
        ]

        # Top 3
        top3 = candidats.sort_values('score_final', ascending=False).head(3)

        print(f"\n👤 {nom} — Top 3 profils :")
        print(f"{'Profil':<12} {'Compat':>8} {'Trust':>8} {'Churn':>8} {'Score Final':>12}")
        print("-" * 55)
        for _, row in top3.iterrows():
            print(f"{row['candidat']:<12} {row['score']:>7}% {row['trust_score']:>7}/100 {row['churn_score']:>7}/100 {row['score_final']:>10}%")

        resultats.append({
            'user'      : nom,
            'top3'      : top3['candidat'].tolist(),
            'scores'    : top3['score_final'].tolist()
        })

    print("\n" + "=" * 55)
    print("✅ Decision Engine terminé !")
    print("=" * 55)
    return resultats

if __name__ == "__main__":
    run_decision_engine()
