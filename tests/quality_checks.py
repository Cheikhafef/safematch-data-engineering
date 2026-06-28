# tests/quality_checks.py
import pandas as pd

# Colonnes optionnelles — NULL est normal
OPTIONAL_COLUMNS = [
    'first_message_sent_at',   # PENDING n'a pas de message
    'invitations_generated_at', # matching pas encore tourné
    'completed_at',             # questionnaire pas fini
    'expires_at'                # peut être null
]

def run_quality_checks(df, table_name):
    """Lancer tous les tests qualité sur un DataFrame"""
    
    print(f"\n🔍 Tests qualité : {table_name}")
    print("-" * 40)
    
    errors = []
    warnings = []

    # TEST 1 — Données manquantes (colonnes obligatoires seulement)
    missing = df.isnull().sum()
    missing = missing[missing > 0]
    # Ignorer les colonnes optionnelles
    missing = missing[~missing.index.isin(OPTIONAL_COLUMNS)]
    
    if not missing.empty:
        for col, count in missing.items():
            warnings.append(f"⚠️  Valeurs manquantes : {col} → {count} lignes")

    # TEST 2 — Doublons
    duplicates = df.duplicated().sum()
    if duplicates > 0:
        errors.append(f"❌ Doublons détectés : {duplicates} lignes")

    # TEST 3 — Table vide
    if len(df) == 0:
        errors.append(f"❌ Table vide !")

    # Afficher les résultats
    if not errors and not warnings:
        print(f"✅ Aucun problème détecté — {len(df)} lignes")
    
    for w in warnings:
        print(w)
    
    for e in errors:
        print(e)

    return {
        "table": table_name,
        "rows": len(df),
        "errors": len(errors),
        "warnings": len(warnings)
    }
def check_users(df):
    """Tests spécifiques pour users"""
    print("\n👥 Tests spécifiques users :")
    
    # Profils incomplets
    incomplete = df[df['first_name'].isnull() | df['gender'].isnull()]
    if len(incomplete) > 0:
        print(f"⚠️  Profils incomplets : {len(incomplete)} users")
    
    # Ages invalides
    if 'age' in df.columns:
        invalid_age = df[(df['age'] < 18) | (df['age'] > 100)]
        if len(invalid_age) > 0:
            print(f"❌ Ages invalides : {len(invalid_age)} users")
    
    # Users sans géoloc
    no_geoloc = df[df['geolocation_enabled'] == False]
    if len(no_geoloc) > 0:
        print(f"⚠️  Sans géolocalisation : {len(no_geoloc)} users")
    
    print(f"✅ Users valides : {len(df) - len(incomplete)}/{len(df)}")


def check_invitations(df):
    """Tests spécifiques pour invitations"""
    print("\n💘 Tests spécifiques invitations :")
    
    # Statuts valides
    valid_statuses = ['PENDING', 'ACCEPTED', 'DECLINED']
    invalid_status = df[~df['status'].isin(valid_statuses)]
    if len(invalid_status) > 0:
        print(f"❌ Statuts invalides : {len(invalid_status)}")
    
    # Résumé statuts
    summary = df['status'].value_counts()
    for status, count in summary.items():
        print(f"   {status} : {count}")


def check_scores(df):
    """Tests spécifiques pour compatibility_scores"""
    print("\n🤖 Tests spécifiques scores :")
    
    # Scores hors limites
    invalid_scores = df[(df['score'] < 0) | (df['score'] > 100)]
    if len(invalid_scores) > 0:
        print(f"❌ Scores invalides : {len(invalid_scores)}")
    else:
        print(f"✅ Tous les scores entre 0 et 100")
    
    # Score moyen
    print(f"📊 Score moyen : {df['score'].mean():.2f}%")
    print(f"📊 Score max   : {df['score'].max():.2f}%")
    print(f"📊 Score min   : {df['score'].min():.2f}%")

# Tables qui peuvent être vides légitimement
EMPTY_OK_TABLES = ['invitations', 'matches', 'reports']

def run_quality_checks(df, table_name):
    if len(df) == 0:
        if table_name in EMPTY_OK_TABLES:
            print(f"✅ Table vide — normal pour {table_name}")
        else:
            errors.append(f"❌ Table vide !")    
