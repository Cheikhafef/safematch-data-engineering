# transform/users.py
import pandas as pd
from datetime import datetime

def transform_users(df):
    """Transformer et nettoyer les données users"""

    # Calculer l'âge
    df['age'] = df['date_of_birth'].apply(
        lambda x: datetime.now().year - x.year
        if pd.notnull(x) else None
    )

    # Nettoyer les valeurs manquantes
    df['geolocation_enabled'] = df['geolocation_enabled'].fillna(False)
    df['weekly_invitations_left'] = df['weekly_invitations_left'].fillna(3)

    # Profil complet ?
    df['profile_complete'] = (
        df['first_name'].notnull() &
        df['gender'].notnull() &
        df['geolocation_enabled'] == True
    )

    print(f"✅ Users transformés : {len(df)} lignes")
    print(f"📊 Profils complets : {df['profile_complete'].sum()}/{len(df)}")

    return df
