import sys
sys.path.append('/home/cheik/safematch-pipeline')
# tests/run_tests.py
from extract.postgres import extract_users, extract_invitations, extract_matches, extract_questions
from transform.users import transform_users
from transform.invitations import transform_invitations
from transform.vectors import build_user_vector, calculate_all_scores
from tests.quality_checks import run_quality_checks, check_users, check_invitations, check_scores
from extract.postgres import extract_questionnaires, extract_answers
from extract.postgres import extract_reports
def main():
    # Extraction
    df_users = extract_users()
    df_invitations = extract_invitations()
    df_matches = extract_matches()
    df_questions = extract_questions()
    df_questionnaires = extract_questionnaires()
    df_answers = extract_answers()
    # Transformation
    df_users = transform_users(df_users)
    df_invitations = transform_invitations(df_invitations)
    df_vectors = build_user_vector(df_users)
    df_scores = calculate_all_scores(df_vectors)

    # TESTS QUALITÉ
    print('=' * 50)
    print('🧪 RAPPORT QUALITÉ DES DONNÉES')
    print('=' * 50)

    run_quality_checks(df_users, 'users')
    check_users(df_users)

    run_quality_checks(df_invitations, 'invitations')
    check_invitations(df_invitations)

    run_quality_checks(df_matches, 'matches')
    run_quality_checks(df_questions, 'questions')

    run_quality_checks(df_scores, 'compatibility_scores')
    check_scores(df_scores)

    run_quality_checks(df_questionnaires, 'questionnaires')
    run_quality_checks(df_answers, 'answers')
    # Test spécifique questionnaires
    print("\n📋 Tests spécifiques questionnaires :")
    completes = df_questionnaires['completed_at'].notnull().sum()
    total = len(df_questionnaires)
    taux = round(completes/total*100) if total > 0 else 0
    print(f"✅ Complétés : {completes}/{total} ({taux}%)")

    print('=' * 50)
    print('✅ Tests qualité terminés !')
    
    # Test spécifique answers
    print("\n📝 Tests spécifiques answers :")
    invalid = df_answers[
        (df_answers['answer_value'] < 1) | 
        (df_answers['answer_value'] > 4)
    ]   
    if len(invalid) > 0:
        print(f"❌ Scores invalides : {len(invalid)}")
    else:
        print(f"✅ Tous les scores entre 1 et 4")
    print(f"📊 Score moyen : {df_answers['answer_value'].mean():.2f}")

    # Tests reports
    df_reports = extract_reports()
    run_quality_checks(df_reports, 'reports')

    print("\n🛡️ Tests spécifiques reports :")
    if len(df_reports) == 0:
        print("✅ Aucun signalement — table prête")
    else:
        pending = len(df_reports[df_reports['status'] == 'PENDING'])
        print(f"⏳ En attente : {pending}")
        print(f"📊 Total : {len(df_reports)}")
        
if __name__ == "__main__":
    main()
