# transform/invitations.py
import pandas as pd

def transform_invitations(df):
    """Transformer et analyser les invitations"""

    # Statut en majuscules propre
    df['status'] = df['status'].str.upper()

    # Invitation expirée ? (correction timezone)
    df['is_expired'] = (
        df['expires_at'].notnull() &
        (df['expires_at'] < pd.Timestamp.now())
    )

    # A généré un message ?
    df['has_message'] = df['first_message_sent_at'].notnull()

    # Résumé par statut
    summary = df.groupby('status').size().reset_index(name='count')
    print(f"✅ Invitations transformées : {len(df)} lignes")
    print(f"📊 Résumé par statut :")
    print(summary)

    return df
