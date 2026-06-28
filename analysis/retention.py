# analysis/retention.py
import sys
sys.path.append('/home/cheik/safematch-pipeline')

import pandas as pd
from extract.postgres import extract_questionnaires

def calculate_retention():
    """Calculer la rétention basée sur l'activité questionnaire"""

    print("\n" + "=" * 50)
    print("📊 ANALYSE RÉTENTION SAFEMATCH")
    print("=" * 50)

    df_q = extract_questionnaires()

    if len(df_q) == 0:
        print("⏳ Pas encore de données de rétention")
        return

    now = pd.Timestamp.now(tz='UTC')
    df_q['started_at'] = pd.to_datetime(df_q['started_at'], utc=True)
    df_q['days_ago'] = (now - df_q['started_at']).dt.days

    print(f"\n👥 Total sessions questionnaire : {len(df_q)}")
    print(f"👤 Users uniques actifs : {df_q['user_id'].nunique()}")

    # Activité par période
    j7  = df_q[df_q['days_ago'] <= 7]['user_id'].nunique()
    j14 = df_q[df_q['days_ago'] <= 14]['user_id'].nunique()
    j30 = df_q[df_q['days_ago'] <= 30]['user_id'].nunique()

    print(f"\n📅 Actifs sur 7 derniers jours  : {j7}")
    print(f"📅 Actifs sur 14 derniers jours : {j14}")
    print(f"📅 Actifs sur 30 derniers jours : {j30}")

    # Taux de complétion
    completes = df_q['completed_at'].notnull().sum()
    taux = round(completes / len(df_q) * 100)
    print(f"\n✅ Taux complétion : {completes}/{len(df_q)} ({taux}%)")

    print("=" * 50)

if __name__ == "__main__":
    calculate_retention()