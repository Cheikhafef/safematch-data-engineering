# extract/postgres.py
import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv
import os

# Charger les variables d'environnement
load_dotenv()

def get_engine():
    """Créer la connexion PostgreSQL"""
    url = (
        f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
        f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    )
    return create_engine(url)

def extract_users():
    """Extraire tous les utilisateurs"""
    engine = get_engine()
    query = """
        SELECT
            id,
            first_name,
            gender,
            orientation,
            date_of_birth,
            geolocation_enabled,
            weekly_invitations_left,
            extra_invitations,
            min_age_preference,
            max_age_preference,
            max_distance_km_preference,
            latitude,
            longitude,
            invitations_generated_at
        FROM users
    """
    df = pd.read_sql(query, engine)
    print(f"✅ Users extraits : {len(df)} lignes")
    return df

def extract_invitations():
    """Extraire toutes les invitations"""
    engine = get_engine()
    query = """
        SELECT
            id,
            user_id,
            candidate_user_id,
            status,
            generated_at,
            expires_at,
            first_message_sent_at
        FROM invitations
    """
    df = pd.read_sql(query, engine)
    print(f"✅ Invitations extraites : {len(df)} lignes")
    return df

def extract_matches():
    """Extraire tous les matches"""
    engine = get_engine()
    query = """
        SELECT
            id,
            user_id,
            user2_id,
            invitation_id,
            created_at
        FROM matches
    """
    df = pd.read_sql(query, engine)
    print(f"✅ Matches extraits : {len(df)} lignes")
    return df
def extract_questions():
    """Extraire toutes les questions"""
    engine = get_engine()
    query = """
        SELECT id, relation_type, question_text,
               left_label, right_label, 
               order_index, is_mandatory
        FROM questions
        ORDER BY relation_type, order_index
    """
    df = pd.read_sql(query, engine)
    print(f"✅ Questions extraites : {len(df)} lignes")
    return df
def extract_questionnaires():
    """Extraire les questionnaires"""
    engine = get_engine()
    query = """
        SELECT id, user_id, relation_type,
               started_at, completed_at
        FROM questionnaires
    """
    df = pd.read_sql(query, engine)
    print(f"✅ Questionnaires extraits : {len(df)} lignes")
    return df

def extract_answers():
    """Extraire les réponses"""
    engine = get_engine()
    query = """
        SELECT id, questionnaire_id, question_id,
               answer_value, answered_at
        FROM answers
    """
    df = pd.read_sql(query, engine)
    print(f"✅ Answers extraites : {len(df)} lignes")
    return df

def extract_reports():
    """Extraire les signalements"""
    engine = get_engine()
    query = """
        SELECT id, reporter_id, reported_id,
               reason, status, created_at
        FROM reports
    """
    df = pd.read_sql(query, engine)
    print(f"✅ Reports extraits : {len(df)} lignes")
    return df