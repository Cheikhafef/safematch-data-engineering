# analysis/alerts.py
import sys
sys.path.append('/home/cheik/safematch-pipeline')

import pandas as pd
from extract.postgres import (
    extract_users, extract_invitations,
    extract_matches, extract_reports
)

# ─────────────────────────────
# SEUILS CONFIGURABLES
# ─────────────────────────────
THRESHOLDS = {
    "acceptance_rate": 30,
    "report_rate": 20,
    "match_drop": 0.5,
    "report_spike": 1.0,
    "min_previous_volume": 5,
    "min_invitations_7j": 10,
    "min_users_for_match_check": 50
}

def run_alerts():
    """Alertes data production-grade — Safematch"""

    print("\n" + "=" * 50)
    print("🚨 ALERTES DATA — SAFEMATCH")
    print("=" * 50)

    alerts = []
    now = pd.Timestamp.now(tz='UTC')

    # ─────────────────────────────
    # ALERTE 0 — Erreurs pipeline
    # ─────────────────────────────
    try:
        df_users = extract_users()
        df_invitations = extract_invitations()
        df_matches = extract_matches()
        df_reports = extract_reports()

        if df_users is None or df_invitations is None:
            return ["🚨 Données non chargées — pipeline cassé"]

    except Exception as e:
        print(f"🚨 ERREUR PIPELINE : {e}")
        return ["🚨 Pipeline en erreur — extraction impossible"]

    # Conversion datetime une seule fois
    if len(df_matches) > 0:
        df_matches['created_at'] = pd.to_datetime(
            df_matches['created_at'], utc=True
        )
    if len(df_reports) > 0:
        df_reports['created_at'] = pd.to_datetime(
            df_reports['created_at'], utc=True
        )
    if len(df_invitations) > 0 and 'generated_at' in df_invitations.columns:
        df_invitations['generated_at'] = pd.to_datetime(
            df_invitations['generated_at'], utc=True
        )

    total_inv = len(df_invitations)
    total_users = len(df_users)
    total_reports = len(df_reports)

    # ─────────────────────────────
    # ALERTE 1 — Taux acceptation
    # ─────────────────────────────
    if total_inv > 0:
        accepted = len(df_invitations[df_invitations['status'] == 'ACCEPTED'])
        taux = round(accepted/total_inv*100)
        if taux < THRESHOLDS["acceptance_rate"]:
            alerts.append(f"⚠️ Taux d'acceptation faible : {taux}% (seuil : {THRESHOLDS['acceptance_rate']}%)")
        else:
            print(f"✅ Taux acceptation : {taux}%")

    # ─────────────────────────────
    # ALERTE 2 — Pas de match récent
    # ─────────────────────────────
    if len(df_matches) == 0:
        alerts.append("🚨 Aucun match créé — pipeline matching inactif ?")
    else:
        dernier_match = df_matches['created_at'].max()
        jours = (now - dernier_match).days
        if jours > 3:
            alerts.append(f"⚠️ Pas de nouveau match depuis {jours} jours")
        else:
            print(f"✅ Dernier match : il y a {jours} jour(s)")

    # ─────────────────────────────
    # ALERTE 3 — Absence activité
    # ─────────────────────────────
    if total_inv == 0:
        alerts.append("🚨 Aucune invitation — pas d'activité utilisateur")
    else:
        print(f"✅ Activité détectée : {total_inv} invitations")

    # ─────────────────────────────
    # ALERTE 4 — Taux reports élevé
    # ─────────────────────────────
    if total_users > 0:
        taux_rep = round(total_reports/total_users*100)
        if taux_rep > THRESHOLDS["report_rate"]:
            alerts.append(f"🚨 Taux signalement élevé : {taux_rep}%")
        else:
            print(f"✅ Taux signalement : {taux_rep}%")

    # ─────────────────────────────
    # ALERTE 5 — Chute brutale matchs (TREND)
    # ─────────────────────────────
    if len(df_matches) > 0:
        recent = df_matches[df_matches['created_at'] > now - pd.Timedelta(days=7)]
        previous = df_matches[
            (df_matches['created_at'] <= now - pd.Timedelta(days=7)) &
            (df_matches['created_at'] > now - pd.Timedelta(days=14))
        ]
        if len(previous) >= THRESHOLDS["min_previous_volume"]:
            drop = 1 - (len(recent) / len(previous))
            if drop > THRESHOLDS["match_drop"]:
                alerts.append(f"🚨 Chute brutale matchs : -{int(drop*100)}% sur 7 jours")
            else:
                print(f"✅ Tendance matchs : stable")
        else:
            print(f"✅ Pas assez d'historique pour trend matchs")

    # ─────────────────────────────
    # ALERTE 6 — Spike reports (TREND)
    # ─────────────────────────────
    if len(df_reports) > 0:
        recent_rep = df_reports[df_reports['created_at'] > now - pd.Timedelta(days=7)]
        previous_rep = df_reports[
            (df_reports['created_at'] <= now - pd.Timedelta(days=7)) &
            (df_reports['created_at'] > now - pd.Timedelta(days=14))
        ]
        if len(previous_rep) >= THRESHOLDS["min_previous_volume"]:
            increase = (len(recent_rep) / len(previous_rep)) - 1
            if increase > THRESHOLDS["report_spike"]:
                alerts.append(f"🚨 Explosion des reports : +{int(increase*100)}%")
            else:
                print(f"✅ Tendance reports : stable")

    # ─────────────────────────────
    # ALERTE 7 — Activité faible
    # ─────────────────────────────
    if 'generated_at' in df_invitations.columns and total_inv > 0:
        recent_inv = df_invitations[
            df_invitations['generated_at'] > now - pd.Timedelta(days=7)
        ]
        if len(recent_inv) < THRESHOLDS["min_invitations_7j"]:
            alerts.append(f"⚠️ Activité faible : {len(recent_inv)} invitations sur 7 jours")

    # ─────────────────────────────
    # ALERTE 8 — Incohérence métier
    # ─────────────────────────────
    if total_users > THRESHOLDS["min_users_for_match_check"] and len(df_matches) == 0:
        alerts.append("🚨 0 match malgré base users active — algo cassé ?")

    # ─────────────────────────────
    # SCORE SANTÉ PIPELINE
    # ─────────────────────────────
    health_score = max(0, 100 - (len(alerts) * 10))

    print("\n" + "=" * 50)
    print(f"📊 Score santé pipeline : {health_score}/100")
    if len(alerts) == 0:
        print("✅ AUCUNE ALERTE — tout est normal !")
    else:
        print(f"⚠️ {len(alerts)} ALERTE(S) DÉTECTÉE(S) :")
        for alert in alerts:
            print(f"  {alert}")
    print("=" * 50)

    return alerts, health_score

if __name__ == "__main__":
    run_alerts()