# analysis/churn_prediction.py
"""
Prédiction de churn — Safematch MVP
Détecte les users qui risquent de partir
"""
import sys
sys.path.append('/home/cheik/safematch-pipeline')

import pandas as pd
from extract.postgres import (
    extract_users, extract_invitations,
    extract_questionnaires, extract_matches
)
from transform.users import transform_users
from transform.invitations import transform_invitations

def predict_churn():
    """Prédit le risque de churn pour chaque utilisateur"""

    print("\n" + "=" * 55)
    print("📉 PRÉDICTION CHURN — SAFEMATCH")
    print("=" * 55)

    # Extraction
    df_users          = transform_users(extract_users())
    df_invitations    = transform_invitations(extract_invitations())
    df_questionnaires = extract_questionnaires()
    df_matches        = extract_matches()

    now = pd.Timestamp.now(tz='UTC')
    results = []

    for _, user in df_users.iterrows():
        uid   = user['id']
        score = 0
        signaux = []

        # ─────────────────────────────
        # SIGNAL 1 — Pas de questionnaire
        # ─────────────────────────────
        user_q = df_questionnaires[df_questionnaires['user_id'] == uid]
        if len(user_q) == 0:
            score += 30
            signaux.append("❌ Jamais commencé le questionnaire")
        else:
            completes = user_q['completed_at'].notnull().sum()
            if completes == 0:
                score += 20
                signaux.append("⚠️ Questionnaire commencé mais jamais complété")

        # ─────────────────────────────
        # SIGNAL 2 — Pas d'invitation reçue
        # ─────────────────────────────
        user_inv = df_invitations[df_invitations['user_id'] == uid]
        if len(user_inv) == 0:
            score += 25
            signaux.append("❌ Aucune invitation reçue")
        else:
            # Invitations toutes ignorées
            pending = len(user_inv[user_inv['status'] == 'PENDING'])
            if pending == len(user_inv):
                score += 15
                signaux.append("⚠️ Toutes les invitations ignorées")

        # ─────────────────────────────
        # SIGNAL 3 — Aucun match
        # ─────────────────────────────
        if len(df_matches) > 0:
            user_matches = df_matches[
                (df_matches['user_id'] == uid) |
                (df_matches['user2_id'] == uid)
            ]
            if len(user_matches) == 0:
                score += 20
                signaux.append("⚠️ Aucun match créé")

        # ─────────────────────────────
        # SIGNAL 4 — Profil incomplet
        # ─────────────────────────────
        if not user.get('profile_complete'):
            score += 25
            signaux.append("❌ Profil incomplet")

        # ─────────────────────────────
        # LABEL DE RISQUE
        # ─────────────────────────────
        if score >= 70:
            label = "🔴 Churn imminent"
            action = "→ Envoyer profils très engageants en priorité"
        elif score >= 40:
            label = "🟠 Risque modéré"
            action = "→ Améliorer les suggestions de profils"
        elif score >= 20:
            label = "🟡 Faible risque"
            action = "→ Surveiller l'activité"
        else:
            label = "🟢 Actif"
            action = "→ Continuer normalement"

        results.append({
            'user_id'     : uid,
            'first_name'  : user['first_name'] if pd.notna(user['first_name']) else f"user_id={uid} (Firebase réel)",
            'churn_score' : min(score, 100),
            'label'       : label,
            'action'      : action,
            'signaux'     : ' | '.join(signaux) if signaux else '✅ Aucun signal'
        })

    df_churn = pd.DataFrame(results).sort_values(
        'churn_score', ascending=False
    )

    # Affichage
    print(f"\n{'Utilisateur':<12} {'Score':>6} {'Label':<20}")
    print("-" * 55)
    for _, row in df_churn.iterrows():
        print(f"{row['first_name']:<12} {row['churn_score']:>5}/100  {row['label']}")
        print(f"  {row['action']}")
        print(f"  Signaux: {row['signaux']}")
        print()

    risques = len(df_churn[df_churn['churn_score'] >= 70])
    print(f"📊 Users à risque immédiat : {risques}/{len(df_churn)}")
    print("=" * 55)

    return df_churn

if __name__ == "__main__":
    predict_churn()
