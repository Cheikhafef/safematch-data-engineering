# main.py
from extract.postgres import extract_questionnaires, extract_answers
from extract.postgres import extract_users, extract_invitations, extract_matches
from transform.users import transform_users
from transform.invitations import transform_invitations
from transform.matches import transform_matches
from load.bigquery import load_to_bigquery
from extract.postgres import extract_questions
def run_pipeline():
    """Pipeline ETL complet"""
    print("🚀 Démarrage du pipeline ETL Safematch...")
    print("=" * 50)

    # EXTRACT
    print("\n📥 EXTRACTION...")
    df_users = extract_users()
    df_invitations = extract_invitations()
    df_matches = extract_matches()
    df_questions = extract_questions()
    df_questionnaires = extract_questionnaires()
    df_answers = extract_answers()
    # TRANSFORM
    print("\n🔄 TRANSFORMATION...")
    df_users = transform_users(df_users)
    df_invitations = transform_invitations(df_invitations)
    df_matches = transform_matches(df_matches)

    from transform.vectors import build_vector_from_answers, calculate_all_scores
    ...
    df_vectors = build_vector_from_answers(df_users, df_questionnaires, df_answers)
    
    # Après transform_users
    
    df_scores = calculate_all_scores(df_vectors)

    # Dans le chargement BigQuery
    load_to_bigquery(df_vectors[['user_id', 'first_name']], "user_vectors")
    load_to_bigquery(df_scores, "compatibility_scores")
    load_to_bigquery(df_questions, "questions")
    load_to_bigquery(df_questionnaires, "questionnaires")
    load_to_bigquery(df_answers, "answers")
    # LOAD
    print("\n📤 CHARGEMENT BIGQUERY...")
    load_to_bigquery(df_users, "users")
    load_to_bigquery(df_invitations, "invitations")
    load_to_bigquery(df_matches, "matches")

    print("\n" + "=" * 50)
    print("✅ Pipeline ETL terminé avec succès !")
    #reporting
    from extract.postgres import extract_reports
    df_reports = extract_reports()
    load_to_bigquery(df_reports, "reports")
    #churn
    from analysis.churn_prediction import predict_churn
    df_churn = predict_churn()
    load_to_bigquery(df_churn[['user_id','first_name','churn_score','label']], "churn_scores")
if __name__ == "__main__":
    run_pipeline()
