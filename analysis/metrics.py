# analysis/metrics.py
import sys
sys.path.append('/home/cheik/safematch-pipeline')

import pandas as pd
from extract.postgres import (
    extract_users, extract_invitations,
    extract_matches, extract_reports
)
from transform.invitations import transform_invitations

def calculate_metrics():
    """Métriques produit MVP — version senior product-grade"""

    print("\n" + "=" * 50)
    print("📊 MÉTRIQUES PRODUIT MVP — SAFEMATCH")
    print("=" * 50)

    # Extraction
    df_users       = extract_users()
    df_invitations = transform_invitations(extract_invitations())
    df_matches     = extract_matches()
    df_reports     = extract_reports()

    # Validation colonnes critiques
    required_cols = ['status', 'user_id']
    for col in required_cols:
        if col not in df_invitations.columns:
            raise ValueError(f"Colonne manquante dans invitations: {col}")

    total_users   = len(df_users)
    total_inv     = len(df_invitations)
    total_matches = len(df_matches)
    total_reports = len(df_reports)

    accepted = len(df_invitations[
        df_invitations['status'] == 'ACCEPTED'
    ]) if total_inv > 0 else 0

    results = {}

    # ─────────────────────────────
    # 1. Taux d'acceptation
    # ─────────────────────────────
    print("\n📨 INVITATIONS")
    if total_inv > 0:
        taux_acc = round(accepted / total_inv * 100)
        declined = len(df_invitations[df_invitations['status'] == 'DECLINED'])
        pending  = len(df_invitations[df_invitations['status'] == 'PENDING'])
        print(f"  Total        : {total_inv}")
        print(f"  Acceptées    : {accepted} ({taux_acc}%)")
        print(f"  Refusées     : {declined}")
        print(f"  En attente   : {pending}")
        results["acceptance_rate"] = taux_acc
    else:
        print("  ⏳ Pas encore d'invitations")
        results["acceptance_rate"] = 0

    # ─────────────────────────────
    # 2. Taux de conversion match
    # ─────────────────────────────
    print("\n🤝 MATCHING")
    if accepted > 0:
        match_conversion_rate = round(total_matches / accepted * 100)
        print(f"  Total matchs             : {total_matches}")
        print(f"  Match conversion rate    : {match_conversion_rate}%")
        print(f"  (matchs / invitations acceptées)")
        results["match_conversion_rate"] = match_conversion_rate
    else:
        print("  ⏳ Pas encore de matchs")
        results["match_conversion_rate"] = 0

    # ─────────────────────────────
    # 3. Temps moyen avant premier message
    # ─────────────────────────────
    print("\n💬 PREMIER MESSAGE")
    results["avg_time_to_message_minutes"] = None
    results["median_time_to_message_minutes"] = None

    if total_inv > 0 and 'first_message_sent_at' in df_invitations.columns:
        df_with_msg = df_invitations[
            df_invitations['first_message_sent_at'].notnull() &
            (df_invitations['status'] == 'ACCEPTED')
        ].copy()

        if len(df_with_msg) > 0 and 'generated_at' in df_invitations.columns:
            df_with_msg['generated_at'] = pd.to_datetime(
                df_with_msg['generated_at'], utc=True
            )
            df_with_msg['first_message_sent_at'] = pd.to_datetime(
                df_with_msg['first_message_sent_at'], utc=True
            )
            df_with_msg['temps_minutes'] = (
                df_with_msg['first_message_sent_at'] -
                df_with_msg['generated_at']
            ).dt.total_seconds() / 60

            # Filtrer timestamps invalides
            df_with_msg = df_with_msg[df_with_msg['temps_minutes'] >= 0]

            if len(df_with_msg) > 0:
                moyenne = round(df_with_msg['temps_minutes'].mean())
                mediane = round(df_with_msg['temps_minutes'].median())
                print(f"  Moyenne      : {moyenne} min")
                print(f"  Médiane      : {mediane} min (plus fiable)")
                results["avg_time_to_message_minutes"] = moyenne
                results["median_time_to_message_minutes"] = mediane
            else:
                print("  ⏳ Données invalides filtrées")
        else:
            print("  ⏳ Pas encore de messages envoyés")
    else:
        print("  ⏳ Données non disponibles")

    # ─────────────────────────────
    # 4. % invitations avec message
    # ─────────────────────────────
    print("\n🗣️ CONVERSATIONS")
    if total_inv > 0 and 'has_message' in df_invitations.columns:
        avec_message = len(df_invitations[df_invitations['has_message'] == True])
        pct_inv_avec_msg = round(avec_message / total_inv * 100)
        print(f"  Invitations avec message : {avec_message}/{total_inv} ({pct_inv_avec_msg}%)")
        results["pct_invitations_with_message"] = pct_inv_avec_msg
    else:
        print("  ⏳ Pas encore de conversations")
        results["pct_invitations_with_message"] = 0

    # ─────────────────────────────
    # 5. Taux de signalement (sur matchs)
    # ─────────────────────────────
    print("\n🛡️ SÉCURITÉ")
    if total_matches > 0:
        taux_report = round(total_reports / total_matches * 100)
        print(f"  Signalements : {total_reports}")
        print(f"  Taux report  : {taux_report}% (reports / matchs)")
        results["report_rate_per_match"] = taux_report
    else:
        print("  ✅ Aucun signalement")
        results["report_rate_per_match"] = 0

    # ─────────────────────────────
    # 6. Taux d'engagement (KPI crucial)
    # ─────────────────────────────
    print("\n🔥 ENGAGEMENT")
    if total_users > 0 and total_inv > 0:
        active_users = df_invitations['user_id'].nunique()
        taux_engagement = round(active_users / total_users * 100)
        print(f"  Users actifs : {active_users}/{total_users} ({taux_engagement}%)")
        results["engagement_rate"] = taux_engagement
    else:
        print("  ⏳ Pas encore de données d'engagement")
        results["engagement_rate"] = 0

    # ─────────────────────────────
    # 7. Funnel complet
    # ─────────────────────────────
    results["funnel"] = {
        "users"       : total_users,
        "invitations" : total_inv,
        "accepted"    : accepted,
        "matches"     : total_matches
    }

    print("\n🎯 FUNNEL RÉSUMÉ")
    print(f"  Users → Invitations → Acceptées → Matchs")
    print(f"  {total_users}    →  {total_inv}          →  {accepted}         →  {total_matches}")

    print("\n" + "=" * 50)
    print("✅ Métriques calculées avec succès !")
    print("=" * 50)

    return results

if __name__ == "__main__":
    metrics = calculate_metrics()
    print("\n📋 Résumé final :")
    for k, v in metrics.items():
        print(f"  {k} : {v}")