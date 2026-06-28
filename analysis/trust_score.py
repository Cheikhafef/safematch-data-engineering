# analysis/trust_score.py
"""
Trust Score — Score de fiabilité utilisateur
Safematch MVP
"""
import sys
sys.path.append('/home/cheik/safematch-pipeline')

import pandas as pd
from extract.postgres import (
    extract_users, extract_invitations,
    extract_matches, extract_questionnaires,
    extract_reports
)
from transform.users import transform_users
from transform.invitations import transform_invitations

def calculate_trust_score():
    """Calcule le Trust Score pour chaque utilisateur"""

    print("\n" + "=" * 55)
    print("🛡️ TRUST SCORE — SAFEMATCH")
    print("=" * 55)

    # Extraction
    df_users          = transform_users(extract_users())
    df_invitations    = transform_invitations(extract_invitations())
    df_questionnaires = extract_questionnaires()
    df_reports        = extract_reports()
    df_matches        = extract_matches()

    scores = []

    for _, user in df_users.iterrows():
        uid = user['id']
        score = 0
        details = {}

        # ─────────────────────────────
        # CRITÈRE 1 — Profil complet (20 pts)
        # ─────────────────────────────
        if user.get('profile_complete'):
            score += 20
            details['profil_complet'] = 20
        else:
            details['profil_complet'] = 0

        # ─────────────────────────────
        # CRITÈRE 2 — Questionnaire complété (20 pts)
        # ─────────────────────────────
        user_q = df_questionnaires[
            df_questionnaires['user_id'] == uid
        ]
        q_completes = user_q['completed_at'].notnull().sum()
        if q_completes >= 3:
            score += 20
            details['questionnaire'] = 20
        elif q_completes >= 1:
            score += 10
            details['questionnaire'] = 10
        else:
            details['questionnaire'] = 0

        # ─────────────────────────────
        # CRITÈRE 3 — Taux de réponse (20 pts)
        # ─────────────────────────────
        user_inv = df_invitations[
            df_invitations['user_id'] == uid
        ]
        total_inv = len(user_inv)
        if total_inv > 0:
            accepted = len(user_inv[user_inv['status'] == 'ACCEPTED'])
            taux_rep = round(accepted / total_inv * 100)
            pts = round(taux_rep / 100 * 20)
            score += pts
            details['taux_reponse'] = pts
        else:
            details['taux_reponse'] = 10  # neutre si pas d'invitations

        # ─────────────────────────────
        # CRITÈRE 4 — Signalements reçus (20 pts)
        # ─────────────────────────────
        reports_recus = len(df_reports[
            df_reports['reported_id'] == uid
        ]) if len(df_reports) > 0 and 'reported_id' in df_reports.columns else 0

        if reports_recus == 0:
            score += 20
            details['signalements'] = 20
        elif reports_recus == 1:
            score += 10
            details['signalements'] = 10
        else:
            details['signalements'] = 0

        # ─────────────────────────────
        # CRITÈRE 5 — Activité matching (20 pts)
        # ─────────────────────────────
        user_matches = len(df_matches[
            (df_matches['user_id'] == uid) |
            (df_matches['user2_id'] == uid)
        ]) if len(df_matches) > 0 else 0

        if user_matches >= 1:
            score += 20
            details['activite_matching'] = 20
        elif total_inv > 0:
            score += 10
            details['activite_matching'] = 10
        else:
            details['activite_matching'] = 0

        # ─────────────────────────────
        # LABEL DE CONFIANCE
        # ─────────────────────────────
        if score >= 80:
            label = "🟢 Très fiable"
        elif score >= 60:
            label = "🟡 Fiable"
        elif score >= 40:
            label = "🟠 Modéré"
        else:
            label = "🔴 Risqué"

        scores.append({
            'user_id'           : uid,
            'first_name'        : user['first_name'],
            'trust_score'       : score,
            'label'             : label,
            'profil_complet'    : details['profil_complet'],
            'questionnaire'     : details['questionnaire'],
            'taux_reponse'      : details['taux_reponse'],
            'signalements'      : details['signalements'],
            'activite_matching' : details['activite_matching']
        })

    df_trust = pd.DataFrame(scores).sort_values(
        'trust_score', ascending=False
    )

    # Affichage
    print(f"\n{'='*55}")
    print(f"{'Utilisateur':<12} {'Score':>6} {'Label':<15}")
    print(f"{'-'*55}")
    for _, row in df_trust.iterrows():
        print(f"{row['first_name']:<12} {row['trust_score']:>5}/100  {row['label']}")

    print(f"\n📊 Score moyen : {df_trust['trust_score'].mean():.1f}/100")
    print(f"🏆 Plus fiable : {df_trust.iloc[0]['first_name']} ({df_trust.iloc[0]['trust_score']}/100)")
    print(f"⚠️  Moins fiable : {df_trust.iloc[-1]['first_name']} ({df_trust.iloc[-1]['trust_score']}/100)")
    print("=" * 55)
    
    # Charger dans BigQuery
    
    from load.bigquery import load_to_bigquery
    load_to_bigquery(
        df_trust[['user_id','first_name','trust_score','label']],
        "trust_scores"
    )
    print("✅ Trust scores chargés dans BigQuery")
    return df_trust

if __name__ == "__main__":
    calculate_trust_score()

