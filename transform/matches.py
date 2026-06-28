# transform/matches.py
import pandas as pd

def transform_matches(df):
    """Transformer et analyser les matches"""

    if len(df) == 0:
        df['match_age_days'] = []
        print(f"✅ Matches transformés : 0 lignes")
        return df

    # Calculer l'âge du match en jours
    df['match_age_days'] = (
        pd.Timestamp.now(tz='UTC') - 
        pd.to_datetime(df['created_at'], utc=True)
    ).dt.days

    print(f"✅ Matches transformés : {len(df)} lignes")
    print(f"📊 Premier match créé le : {df['created_at'].min()}")

    return df