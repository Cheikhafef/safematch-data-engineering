# analysis/funnel.py
import sys
sys.path.append('/home/cheik/safematch-pipeline')

import pandas as pd
from extract.postgres import (
    extract_users, extract_questionnaires, 
    extract_answers, extract_invitations, 
    extract_matches
)
from transform.users import transform_users

def funnel_complet():
    """Analyser le funnel complet utilisateur"""
    
    print("\n" + "=" * 50)
    print("📊 FUNNEL UTILISATEUR SAFEMATCH")
    print("=" * 50)

    # Extraction
    df_users = transform_users(extract_users())
    df_invitations = extract_invitations()
    df_matches = extract_matches()
    df_questionnaires = extract_questionnaires()
    df_answers = extract_answers()

    # Étape 1 — Inscrits
    total_users = len(df_users)
    print(f"\n1️⃣  Inscrits                : {total_users}")

    # Étape 2 — Profils complets
    profils_complets = df_users['profile_complete'].sum()
    taux_profil = round(profils_complets/total_users*100)
    print(f"2️⃣  Profils complets        : {profils_complets}/{total_users} ({taux_profil}%)")

    # Étape 3 — Questionnaire commencé
    users_questionnaire = df_questionnaires['user_id'].nunique()
    taux_q = round(users_questionnaire/total_users*100)
    print(f"3️⃣  Questionnaire commencé  : {users_questionnaire}/{total_users} ({taux_q}%)")

    # Étape 4 — Questionnaire complété
    completes = df_questionnaires[df_questionnaires['completed_at'].notnull()]['user_id'].nunique()
    taux_complet = round(completes/total_users*100) if total_users > 0 else 0
    
    print(f"4️⃣  Questionnaire complété  : {completes}/{len(df_questionnaires)} ({taux_complet}%)")

    # Étape 5 — Invitations reçues
    users_invitations = df_invitations['user_id'].nunique()
    taux_inv = round(users_invitations/total_users*100)
    print(f"5️⃣  Ont reçu invitations    : {users_invitations}/{total_users} ({taux_inv}%)")

    # Étape 6 — Invitation acceptée
    accepted = len(df_invitations[df_invitations['status'] == 'ACCEPTED'])
    total_inv = len(df_invitations)
    taux_acc = round(accepted/total_inv*100) if total_inv > 0 else 0
    print(f"6️⃣  Invitation acceptée     : {accepted}/{total_inv} ({taux_acc}%)")

    # Étape 7 — Match créé
    total_matches = len(df_matches)
    taux_match = round(total_matches/accepted*100) if accepted > 0 else 0
    print(f"7️⃣  Match créé              : {total_matches}/{accepted} ({taux_match}%)")

    print("\n" + "=" * 50)
    print("💡 Points d'attention :")

    if taux_q < 80:
        print(f"⚠️  Seulement {taux_q}% commencent le questionnaire")
    if taux_complet < 80:
        print(f"⚠️  Seulement {taux_complet}% complètent le questionnaire")
    if taux_acc < 40:
        print(f"⚠️  Taux d'acceptation faible : {taux_acc}%")
    if taux_q >= 80 and taux_complet >= 80:
        print("✅ Bon engagement sur le questionnaire !")

    print("=" * 50)

if __name__ == "__main__":
    funnel_complet()
