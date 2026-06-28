# analysis/kpis_business.py
"""
KPIs Business MVP — Safematch
Objectif : lecture produit claire pour la démo finale
Niveau : Data Product Analyst
"""
import sys
sys.path.append('/home/cheik/safematch-pipeline')

import pandas as pd
from extract.postgres import (
    extract_users, extract_invitations,
    extract_matches, extract_questionnaires,
    extract_reports
)
from transform.users import transform_users
from transform.invitations import transform_invitations
from transform.vectors import build_user_vector, calculate_all_scores

def run_kpis_business():
    """KPIs business pour la démo finale"""

    print("\n" + "=" * 55)
    print("🚀 SAFEMATCH — KPIs BUSINESS MVP")
    print("=" * 55)

    # Extraction
    df_users          = transform_users(extract_users())
    df_invitations    = transform_invitations(extract_invitations())
    df_matches        = extract_matches()
    df_questionnaires = extract_questionnaires()
    df_reports        = extract_reports()
    df_vectors        = build_user_vector(df_users)
    df_scores         = calculate_all_scores(df_vectors)

    total_users   = len(df_users)
    total_inv     = len(df_invitations)
    total_matches = len(df_matches)
    total_reports = len(df_reports)
    accepted      = len(df_invitations[df_invitations['status'] == 'ACCEPTED']) if total_inv > 0 else 0
    avec_msg      = len(df_invitations[df_invitations['has_message'] == True]) if total_inv > 0 and 'has_message' in df_invitations.columns else 0

    # ─────────────────────────────
    # BLOC 1 — ACQUISITION
    # ─────────────────────────────
    print("\n📥 ACQUISITION")
    print("-" * 40)

    profils_complets   = int(df_users['profile_complete'].sum())
    taux_onboarding    = round(profils_complets/total_users*100) if total_users > 0 else 0
    q_users            = df_questionnaires['user_id'].nunique() if len(df_questionnaires) > 0 else 0
    taux_questionnaire = round(q_users/total_users*100) if total_users > 0 else 0

    print(f"  👥 Utilisateurs inscrits     : {total_users}")
    print(f"  ✅ Profils complétés         : {profils_complets}/{total_users} ({taux_onboarding}%)")
    print(f"  📋 Questionnaires commencés  : {q_users}/{total_users} ({taux_questionnaire}%)")

    if taux_onboarding == 100:
        print(f"  💡 Insight : Excellent onboarding — 100% des inscrits ont complété leur profil")
    elif taux_onboarding >= 70:
        print(f"  💡 Insight : Bon onboarding ({taux_onboarding}%) — quelques abandons à surveiller")
    else:
        print(f"  ⚠️  Insight : Onboarding à améliorer ({taux_onboarding}%)")

    # ─────────────────────────────
    # BLOC 2 — ENGAGEMENT
    # ─────────────────────────────
    print("\n🔥 ENGAGEMENT")
    print("-" * 40)

    users_actifs    = df_invitations['user_id'].nunique() if total_inv > 0 else 0
    taux_engagement = round(users_actifs/total_users*100) if total_users > 0 else 0

    print(f"  🎯 Users actifs              : {users_actifs}/{total_users} ({taux_engagement}%)")
    print(f"  📝 Users avec questionnaire  : {q_users}/{total_users} ({taux_questionnaire}%)")
    print(f"  💘 Invitations générées      : {total_inv}")

    if taux_engagement >= 60:
        print(f"  💡 Insight : Fort engagement — majorité des users interagissent")
    elif taux_engagement >= 30:
        print(f"  💡 Insight : Engagement modéré ({taux_engagement}%) — potentiel de croissance")
    else:
        print(f"  ⚠️  Insight : Engagement faible — revoir la mécanique d'invitation")

    # ─────────────────────────────
    # BLOC 3 — CONVERSION + GHOSTING
    # ─────────────────────────────
    print("\n💘 CONVERSION")
    print("-" * 40)

    taux_acceptation = round(accepted/total_inv*100) if total_inv > 0 else 0
    taux_match       = round(total_matches/accepted*100) if accepted > 0 else 0
    taux_msg         = round(avec_msg/total_matches*100) if total_matches > 0 else 0

    # Ghosting rate (accepté + pas de message)
    ghosting      = len(df_invitations[
        (df_invitations['status'] == 'ACCEPTED') &
        (df_invitations['has_message'] == False)
    ]) if total_inv > 0 and 'has_message' in df_invitations.columns else 0
    taux_ghosting = round(ghosting/accepted*100) if accepted > 0 else 0

    print(f"  ✅ Taux acceptation          : {taux_acceptation}%")
    print(f"  🤝 Taux match (/ acceptées)  : {taux_match}%")
    print(f"  💬 Taux conversations        : {taux_msg}%")
    print(f"  👻 Taux ghosting             : {taux_ghosting}%")

    print(f"\n  📊 Funnel de conversion :")
    print(f"     {total_inv} invitations")
    print(f"     → {accepted} acceptée(s)    ({taux_acceptation}%)")
    print(f"     → {total_matches} match(s)  ({taux_match}%)")
    print(f"     → {avec_msg} conversation(s) ({taux_msg}%)")

    if taux_match == 100:
        print(f"  💡 Insight : Chaque invitation acceptée = match — moteur très efficace !")
    if taux_acceptation < 30:
        print(f"  ⚠️  Insight : Taux d'acceptation ({taux_acceptation}%) sous le seuil cible (30%)")
    if taux_ghosting > 50:
        print(f"  🚨 Insight : Ghosting élevé ({taux_ghosting}%) → problème UX ou qualité des profils")
    elif taux_ghosting > 0:
        print(f"  ⚠️  Insight : Ghosting à surveiller ({taux_ghosting}%)")
    else:
        print(f"  💡 Insight : 0% ghosting — toutes les acceptations débouchent sur un échange ✅")

    # ─────────────────────────────
    # BLOC 4 — TIME-TO-MATCH
    # ─────────────────────────────
    print("\n⏱️ VITESSE DE CONVERSION")
    print("-" * 40)

    if len(df_matches) > 0 and total_inv > 0 and 'generated_at' in df_invitations.columns:
        df_invitations['generated_at'] = pd.to_datetime(
            df_invitations['generated_at'], utc=True
        )
        df_matches['created_at'] = pd.to_datetime(
            df_matches['created_at'], utc=True
        )
        premiere_inv = df_invitations['generated_at'].min()
        premier_match = df_matches['created_at'].max()
        time_to_match = round((premier_match - premiere_inv).total_seconds() / 3600, 1)

        print(f"  ⏱️ Time-to-match             : {time_to_match}h")
        if time_to_match < 24:
            print(f"  💡 Insight : Match en moins de 24h — UX très fluide ✅")
        elif time_to_match < 72:
            print(f"  💡 Insight : Match en {time_to_match}h — acceptable")
        else:
            print(f"  ⚠️  Insight : Match long ({time_to_match}h) — friction à réduire")
    else:
        print(f"  ⏳ Pas encore de données time-to-match")

    # ─────────────────────────────
    # BLOC 5 — QUALITÉ DU MATCHING
    # ─────────────────────────────
    print("\n🤖 QUALITÉ DU MATCHING")
    print("-" * 40)

    score_moyen = round(df_scores['score'].mean(), 1) if len(df_scores) > 0 else 0
    score_max   = round(df_scores['score'].max(), 1)  if len(df_scores) > 0 else 0
    score_min   = round(df_scores['score'].min(), 1)  if len(df_scores) > 0 else 0
    paires_100  = len(df_scores[df_scores['score'] == 100])
    paires_80   = len(df_scores[df_scores['score'] >= 80])
    paires_60   = len(df_scores[(df_scores['score'] >= 60) & (df_scores['score'] < 80)])

    print(f"  📊 Score moyen               : {score_moyen}%")
    print(f"  🏆 Score max                 : {score_max}%")
    print(f"  📉 Score min                 : {score_min}%")
    print(f"  ✨ Paires parfaites (100%)    : {paires_100}")
    print(f"  🟢 Paires score ≥ 80%        : {paires_80}")
    print(f"  🟡 Paires score 60-80%       : {paires_60}")

    # Segmentation par score
    print(f"\n  📊 Segmentation par score :")
    total_paires = len(df_scores)
    if total_paires > 0:
        print(f"     Score ≥ 80% : {paires_80}/{total_paires} ({round(paires_80/total_paires*100)}%) → haute compatibilité")
        print(f"     Score 60-80%: {paires_60}/{total_paires} ({round(paires_60/total_paires*100)}%) → compatibilité moyenne")

    if score_moyen >= 80:
        print(f"  💡 Insight : Excellent niveau de compatibilité ({score_moyen}%) — algorithme pertinent")
    elif score_moyen >= 60:
        print(f"  💡 Insight : Bonne compatibilité moyenne ({score_moyen}%)")
    else:
        print(f"  ⚠️  Insight : Compatibilité à améliorer ({score_moyen}%)")

    # ─────────────────────────────
    # BLOC 6 — SEGMENTATION GENRE
    # ─────────────────────────────
    print("\n👥 SEGMENTATION PAR GENRE")
    print("-" * 40)

    if 'gender' in df_users.columns and total_inv > 0:
        df_inv_genre = df_invitations.merge(
            df_users[['id','gender']],
            left_on='user_id',
            right_on='id',
            how='left'
        )
        if 'gender' in df_inv_genre.columns:
            gender_stats = df_inv_genre.groupby('gender').agg(
                invitations=('user_id','count'),
                acceptations=('status', lambda x: (x=='ACCEPTED').sum())
            ).reset_index()
            gender_stats['taux_acc'] = (
                gender_stats['acceptations'] / gender_stats['invitations'] * 100
            ).round(1)
            print(gender_stats[['gender','invitations','acceptations','taux_acc']].to_string(index=False))

    # ─────────────────────────────
    # BLOC 7 — SÉCURITÉ
    # ─────────────────────────────
    print("\n🛡️ SÉCURITÉ & CONFIANCE")
    print("-" * 40)

    taux_report = round(total_reports/total_matches*100) if total_matches > 0 else 0
    print(f"  🚨 Signalements              : {total_reports}")
    print(f"  📊 Taux signalement          : {taux_report}%")

    if total_reports == 0:
        print(f"  💡 Insight : Aucun signalement — environnement sain ✅")
    elif taux_report < 5:
        print(f"  💡 Insight : Très faible taux de signalement ({taux_report}%)")
    else:
        print(f"  ⚠️  Insight : Signalements à surveiller ({taux_report}%)")

    # ─────────────────────────────
    # BLOC 8 — MATCH QUALITY INDEX
    # ─────────────────────────────
    print("\n💎 MATCH QUALITY INDEX")
    print("-" * 40)

    match_quality = round((taux_match * taux_msg) / 100) if taux_match > 0 else 0
    print(f"  💎 Match Quality Index       : {match_quality}/100")
    print(f"     (combine conversion + engagement réel)")

    if match_quality >= 70:
        print(f"  💡 Insight : Très bonne qualité des matchs ✅")
    elif match_quality >= 40:
        print(f"  💡 Insight : Qualité correcte — conversations à stimuler")
    else:
        print(f"  ⚠️  Insight : Qualité à améliorer — peu de conversations après match")

    # ─────────────────────────────
    # BLOC 9 — SCORE MVP GLOBAL
    # ─────────────────────────────
    print("\n🏆 SCORE MVP GLOBAL")
    print("-" * 40)

    # Normalisation data-driven avec seuils cibles
    s_onboarding = min(taux_onboarding, 100)
    s_engagement = min(taux_engagement, 100)
    s_conversion = min(taux_acceptation / 30 * 100, 100)  # cible 30%
    s_matching   = min(score_moyen, 100)
    s_securite   = 100 if total_reports == 0 else max(0, 100 - taux_report * 5)

    score_global = round((
        s_onboarding * 0.20 +
        s_engagement * 0.20 +
        s_conversion * 0.20 +
        s_matching   * 0.30 +
        s_securite   * 0.10
    ))

    print(f"  Onboarding  (20%) : {round(s_onboarding)}/100")
    print(f"  Engagement  (20%) : {round(s_engagement)}/100")
    print(f"  Conversion  (20%) : {round(s_conversion)}/100  (cible 30%)")
    print(f"  Matching    (30%) : {round(s_matching)}/100")
    print(f"  Sécurité    (10%) : {round(s_securite)}/100")
    print(f"\n  🎯 SCORE MVP GLOBAL : {score_global}/100")

    if score_global >= 80:
        print(f"  ✅ MVP solide — prêt pour la phase de test élargie")
    elif score_global >= 60:
        print(f"  ⚠️  MVP correct — quelques axes à améliorer")
    else:
        print(f"  🚨 MVP à renforcer avant lancement")

    # ─────────────────────────────
    # NARRATION DÉMO
    # ─────────────────────────────
    print("\n" + "=" * 55)
    print("🎤 NARRATION DÉMO — PITCH PRODUIT")
    print("=" * 55)
    print(f"""
Safematch — Phase de test interne
──────────────────────────────────
✅ {total_users} utilisateurs inscrits, {taux_onboarding}% avec profil complet
✅ Moteur de compatibilité : score moyen {score_moyen}%
✅ {paires_100} paire(s) avec compatibilité parfaite (100%)
✅ Funnel : {total_inv} invitations → {accepted} acceptée(s) → {total_matches} match(s)
✅ Ghosting : {taux_ghosting}%
✅ Environnement sûr : {total_reports} signalement(s)
✅ Score MVP global : {score_global}/100
✅ Match Quality Index : {match_quality}/100
""")

    print("💡 INSIGHTS CLÉS")
    print("-" * 40)
    print(f"  → Onboarding fort ({taux_onboarding}%) — les users complètent leur profil")
    print(f"  → Moteur pertinent — score moyen {score_moyen}%")
    if taux_ghosting > 30:
        print(f"  → Ghosting ({taux_ghosting}%) — axe d'amélioration UX")
    else:
        print(f"  → Faible ghosting ({taux_ghosting}%) — bonne qualité d'interaction")
    if taux_acceptation < 30:
        print(f"  → Acceptation ({taux_acceptation}%) à améliorer — revoir les suggestions IA")

    print(f"\n🎯 NEXT STEPS")
    print("-" * 40)
    if taux_ghosting > 30:
        print(f"  1. Réduire le ghosting → améliorer la qualité des premières interactions")
    if taux_acceptation < 30:
        print(f"  2. Améliorer le taux d'acceptation → affiner l'algorithme de suggestion")
    if taux_questionnaire < 80:
        print(f"  3. Augmenter le taux de complétion questionnaire → meilleurs vecteurs")
    print(f"  4. Collecter plus de données réelles pour valider les KPIs")
    print(f"  5. Connecter au moteur de matching quand le volume augmente")

    print("\n" + "=" * 55)

    return {
        "taux_onboarding"  : taux_onboarding,
        "taux_engagement"  : taux_engagement,
        "taux_acceptation" : taux_acceptation,
        "taux_match"       : taux_match,
        "taux_ghosting"    : taux_ghosting,
        "score_moyen"      : score_moyen,
        "taux_report"      : taux_report,
        "match_quality"    : match_quality,
        "score_mvp_global" : score_global
    }

if __name__ == "__main__":
    run_kpis_business()
