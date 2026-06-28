# analysis/compatibility_analytics.py
"""
Structure analytique du futur moteur de compatibilité
Niveau : Recommender System / ML Engineer

Layers :
- Feature layer  : vecteurs, scores historisés
- Event layer    : interaction_events
- Label layer    : success/failure
- Training layer : dataset ML-ready
- Eval layer     : calibration, biais, cohérence
- Monitoring     : drift, anomalies
- Versioning     : comparaison inter-versions
"""
import sys
sys.path.append('/home/cheik/safematch-pipeline')

import pandas as pd
from extract.postgres import (
    extract_users, extract_invitations,
    extract_matches, extract_questionnaires,
    extract_answers
)
from transform.users import transform_users
from transform.invitations import transform_invitations
from transform.vectors import build_user_vector, calculate_all_scores

# ─────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────
MODEL_VERSION        = "v1.0.0"
GHOSTING_DELAY_HOURS = 48


# ─────────────────────────────────────────
# 1. HISTORISATION DES SCORES
# ─────────────────────────────────────────
def historize_scores(df_scores):
    """
    Historiser les scores avec model_version
    → permet de comparer les modèles dans le temps
    """
    df = df_scores.copy()
    df['computed_at']   = pd.Timestamp.now(tz='UTC')
    df['snapshot_date'] = pd.Timestamp.now().strftime('%Y-%m-%d')
    df['model_version'] = MODEL_VERSION

    print("\n📸 HISTORISATION DES SCORES")
    print("-" * 40)
    print(f"✅ {len(df)} scores historisés")
    print(f"📅 Snapshot      : {df['snapshot_date'].iloc[0]}")
    print(f"🤖 Model version : {MODEL_VERSION}")
    print(df[['user_a','user_b','score','snapshot_date','model_version']])

    return df[['user_a','user_b','score','computed_at','snapshot_date','model_version']]


# ─────────────────────────────────────────
# 2. ÉVOLUTION DES VECTEURS UTILISATEURS
# ─────────────────────────────────────────
def analyze_vector_evolution(df_questionnaires, df_answers):
    """
    Mesurer l'évolution réelle des réponses dans le temps
    → delta entre sessions = signal de changement de préférences
    """
    print("\n📈 ÉVOLUTION DES VECTEURS")
    print("-" * 40)

    if len(df_answers) == 0 or len(df_questionnaires) == 0:
        print("⏳ Pas encore assez de réponses")
        return None

    df = df_answers.merge(
        df_questionnaires[['id','user_id','relation_type','started_at']],
        left_on='questionnaire_id',
        right_on='id',
        how='left'
    )

    if len(df) == 0:
        print("⏳ Pas de données à analyser")
        return None

    df['started_at'] = pd.to_datetime(df['started_at'], utc=True)
    df = df.sort_values(['user_id', 'started_at'])
    df['delta_score'] = df.groupby('user_id')['answer_value'].diff()

    summary = df.groupby('user_id').agg(
        nb_reponses      =('answer_value', 'count'),
        score_moyen      =('answer_value', 'mean'),
        score_min        =('answer_value', 'min'),
        score_max        =('answer_value', 'max'),
        delta_moyen      =('delta_score', 'mean'),
        derniere_reponse =('started_at', 'max')
    ).reset_index()

    summary['snapshot_date'] = pd.Timestamp.now().strftime('%Y-%m-%d')
    summary['model_version']  = MODEL_VERSION

    def interpret_delta(delta):
        if pd.isna(delta):     return "→ stable (1 session)"
        elif abs(delta) < 0.5: return "→ très stable"
        elif delta > 0:        return f"→ progression +{round(delta, 2)}"
        else:                  return f"→ régression {round(delta, 2)}"

    summary['evolution'] = summary['delta_moyen'].apply(interpret_delta)

    print(f"✅ {len(summary)} users analysés")
    print(summary[['user_id','nb_reponses','score_moyen','evolution']].to_string(index=False))

    return summary


# ─────────────────────────────────────────
# 3. INTERACTIONS LIÉES AUX SCORES
# ─────────────────────────────────────────
def analyze_interactions_vs_scores(df_invitations, df_matches, df_scores, df_users=None):
    """
    Lier scores ↔ interactions réelles
    → valide si bon score = bonne interaction
    """
    print("\n🗣️ INTERACTIONS VS SCORES")
    print("-" * 40)

    results = {}
    now     = pd.Timestamp.now(tz='UTC')

    if len(df_invitations) == 0:
        print("⏳ Pas encore d'interactions")
        return results

    total_inv      = len(df_invitations)
    accepted_count = len(df_invitations[df_invitations['status'] == 'ACCEPTED'])

    if 'has_message' in df_invitations.columns:
        avec_msg = len(df_invitations[df_invitations['has_message'] == True])
        print(f"💬 Avec message : {avec_msg}/{total_inv}")
        results['avec_message'] = avec_msg

    if 'has_message' in df_invitations.columns and 'generated_at' in df_invitations.columns:
        df_inv = df_invitations.copy()
        df_inv['generated_at'] = pd.to_datetime(df_inv['generated_at'], utc=True)
        df_inv['hours_since']  = (now - df_inv['generated_at']).dt.total_seconds() / 3600

        ghosting = len(df_inv[
            (df_inv['status'] == 'ACCEPTED') &
            (df_inv['has_message'] == False) &
            (df_inv['hours_since'] > GHOSTING_DELAY_HOURS)
        ])
        taux_ghosting = round(ghosting/accepted_count*100) if accepted_count > 0 else 0
        print(f"👻 Ghosting (>{GHOSTING_DELAY_HOURS}h) : {ghosting} ({taux_ghosting}%)")
        results['ghosting_rate'] = taux_ghosting

    declined   = len(df_invitations[df_invitations['status'] == 'DECLINED'])
    taux_refus = round(declined/total_inv*100) if total_inv > 0 else 0
    print(f"❌ Refus        : {declined} ({taux_refus}%)")
    results['decline_rate']  = taux_refus
    results['total_matches'] = len(df_matches)

    # Corrélation score ↔ message via prénoms
    if 'has_message' in df_invitations.columns and df_users is not None:
        id_to_name = df_users.set_index('id')['first_name'].to_dict()
        df_inv2    = df_invitations.copy()
        df_inv2['user_a'] = df_inv2['user_id'].map(id_to_name)
        df_inv2['user_b'] = df_inv2['candidate_user_id'].map(id_to_name)

        df_analysis = df_scores.merge(
            df_inv2[['user_a','user_b','has_message']],
            on=['user_a','user_b'],
            how='left'
        )
        if len(df_analysis) > 0 and 'has_message' in df_analysis.columns:
            score_vs_success = df_analysis.groupby('score')['has_message'].mean()
            print(f"\n📊 Corrélation score → message :")
            print(score_vs_success.to_string())

    return results


# ─────────────────────────────────────────
# 4. INTERACTION EVENTS
# ─────────────────────────────────────────
def build_interaction_events(df_invitations, df_matches):
    """
    Table interaction_events — base analytics et ML training
    """
    print("\n📋 INTERACTION EVENTS")
    print("-" * 40)

    events = []
    now    = pd.Timestamp.now(tz='UTC')

    for _, row in df_invitations.iterrows():
        generated_at = row.get('generated_at', now)

        events.append({
            'user_a'    : row.get('user_id'),
            'user_b'    : row.get('candidate_user_id'),
            'event_type': 'invitation_generated',
            'timestamp' : generated_at
        })

        if row.get('status') == 'ACCEPTED':
            events.append({
                'user_a'    : row.get('user_id'),
                'user_b'    : row.get('candidate_user_id'),
                'event_type': 'invitation_accepted',
                'timestamp' : generated_at
            })
        elif row.get('status') == 'DECLINED':
            events.append({
                'user_a'    : row.get('user_id'),
                'user_b'    : row.get('candidate_user_id'),
                'event_type': 'invitation_declined',
                'timestamp' : generated_at
            })

        if row.get('has_message'):
            msg_time = row.get('first_message_sent_at') or row.get('generated_at') or now
            events.append({
                'user_a'    : row.get('user_id'),
                'user_b'    : row.get('candidate_user_id'),
                'event_type': 'message_sent',
                'timestamp' : msg_time
            })

    df_events = pd.DataFrame(events)
    print(f"✅ {len(df_events)} events générés")
    if len(df_events) > 0:
        print(df_events[['user_a','user_b','event_type']].to_string(index=False))

    return df_events


# ─────────────────────────────────────────
# 5. LABELS ML + FEATURES
# ─────────────────────────────────────────
def build_ml_labels(df_invitations, df_scores, df_users=None):
    """
    Dataset ML-ready : features + labels
    success = accepté + message envoyé
    """
    print("\n🎯 LABELS ML + FEATURES")
    print("-" * 40)

    if len(df_invitations) == 0:
        print("⏳ Pas encore de données pour labels")
        return None

    df = df_invitations.copy()

    df['is_success'] = (
        (df['status'] == 'ACCEPTED') &
        (df['has_message'] == True)
    ).astype(int)

    # Merge via prénoms pour correspondre à df_scores
    if df_users is not None:
        id_to_name = {
            row['id']: f"{row['first_name']}_{row['id']}"
            for _, row in df_users.iterrows()
        }
        print(f"   Mapping ID→Nom : {id_to_name}")  # debug
        df['user_a'] = df['user_id'].map(id_to_name)
        df['user_b'] = df['candidate_user_id'].map(id_to_name)
        print(f"   user_a : {df['user_a'].tolist()}")  # debug
        print(f"   user_b : {df['user_b'].tolist()}")  # debug
        df_labels = df.merge(
            df_scores[['user_a','user_b','score']],
            on=['user_a','user_b'],
            how='left'
        )
    else:
        df_labels = df.copy()
        df_labels['score'] = None

    taux_success = round(df['is_success'].mean() * 100)
    print(f"✅ Labels créés : {len(df_labels)}")
    print(f"🎯 Taux succès  : {taux_success}%")
    print(f"   (success = accepté + message envoyé)")

    if 'score' in df_labels.columns:
        print(df_labels[['user_id','candidate_user_id','score','is_success']].to_string(index=False))

    return df_labels


# ─────────────────────────────────────────
# 6. TRAINING DATASET
# ─────────────────────────────────────────
def build_training_dataset(df_scores, df_labels):
    """
    Dataset final prêt pour entraîner un modèle ML
    features : score | label : is_success
    """
    print("\n🧠 TRAINING DATASET")
    print("-" * 40)

    if df_labels is None or len(df_scores) == 0:
        print("⏳ Pas assez de données pour training")
        return None

    if 'user_a' not in df_labels.columns or 'user_b' not in df_labels.columns:
        print("⏳ Colonnes user_a/user_b manquantes dans labels")
        return None

    training_df = df_scores.merge(
        df_labels[['user_a','user_b','is_success']],
        on=['user_a','user_b'],
        how='inner'
    )

    if len(training_df) == 0:
        print("⏳ Pas de correspondance scores ↔ labels")
        return None

    print(f"✅ Training dataset : {len(training_df)} lignes")
    print(f"   Features : score | Label : is_success")
    print(training_df[['user_a','user_b','score','is_success']].to_string(index=False))

    return training_df


# ─────────────────────────────────────────
# 7. CALIBRATION DU SCORE
# ─────────────────────────────────────────
def analyze_score_calibration(df_scores, df_invitations, df_users=None):
    """
    Calibration : score → probabilité réelle de succès
    """
    print("\n🎯 CALIBRATION DU SCORE")
    print("-" * 40)

    if len(df_invitations) == 0 or 'has_message' not in df_invitations.columns:
        print("⏳ Pas assez de données pour calibration")
        return None

    if df_users is not None:
        id_to_name = df_users.set_index('id')['first_name'].to_dict()
        df_inv     = df_invitations.copy()
        df_inv['user_a'] = df_inv['user_id'].map(id_to_name)
        df_inv['user_b'] = df_inv['candidate_user_id'].map(id_to_name)
        df = df_scores.merge(
            df_inv[['user_a','user_b','has_message']],
            on=['user_a','user_b'],
            how='left'
        )
    else:
        print("⏳ df_users requis pour calibration")
        return None

    if len(df) == 0 or 'has_message' not in df.columns:
        print("⏳ Pas de correspondance scores ↔ invitations")
        return None

    df['score_bin'] = pd.cut(
        df['score'],
        bins=[0,10,20,30,40,50,60,70,80,90,100],
        labels=['0-10','10-20','20-30','30-40','40-50',
                '50-60','60-70','70-80','80-90','90-100']
    )

    calibration = df.groupby('score_bin', observed=True).agg(
        nb_paires  =('score', 'count'),
        score_moyen=('score', 'mean'),
        taux_succes=('has_message', 'mean')
    ).reset_index()

    df['has_message_num'] = df['has_message'].apply(
    lambda x: 1 if x == True else 0
    )
    calibration = df.groupby('score_bin', observed=True).agg(
        nb_paires  =('score', 'count'),
        score_moyen=('score', 'mean'),
        taux_succes=('has_message_num', 'mean')
    ).reset_index()
    calibration['taux_succes_pct'] = (calibration['taux_succes'] * 100).round(1)

    print("📊 Score bin → Taux de succès réel :")
    print(calibration[['score_bin','nb_paires','score_moyen','taux_succes_pct']].to_string(index=False))

    for _, row in calibration.iterrows():
        if row['nb_paires'] > 0:
            expected  = row['score_moyen'] / 100
            actual    = row['taux_succes']
            gap       = actual - expected
            if abs(gap) > 0.2:
                direction = "surestimé" if gap < 0 else "sous-estimé"
                print(f"⚠️ Zone {row['score_bin']}% → score {direction} ({round(gap*100)}% d'écart)")

    return calibration


# ─────────────────────────────────────────
# 8. ANALYSE DES BIAIS
# ─────────────────────────────────────────
def analyze_bias(df_users, df_invitations, df_scores):
    """
    Détecter les biais : genre, âge, relation_type
    """
    print("\n⚖️ ANALYSE DES BIAIS")
    print("-" * 40)

    if len(df_invitations) == 0 or len(df_users) == 0:
        print("⏳ Pas assez de données pour analyse biais")
        return None

    bias_results = {}

    if 'gender' in df_users.columns:
        df_inv_users = df_invitations.merge(
            df_users[['id','gender']],
            left_on='user_id',
            right_on='id',
            how='left'
        )
        if 'gender' in df_inv_users.columns:
            gender_stats = df_inv_users.groupby('gender').agg(
                nb_invitations  =('user_id', 'count'),
                taux_acceptation=('status', lambda x: round((x == 'ACCEPTED').mean() * 100, 1))
            )
            print("📊 Biais genre :")
            print(gender_stats.to_string())
            bias_results['gender'] = gender_stats

            if len(gender_stats) > 1:
                gap = gender_stats['taux_acceptation'].max() - gender_stats['taux_acceptation'].min()
                if gap > 20:
                    print(f"🚨 Biais genre détecté : écart de {round(gap)}%")
                else:
                    print(f"✅ Pas de biais genre significatif (écart : {round(gap)}%)")

    if 'age' in df_users.columns:
        print("\n📊 Répartition par âge :")
        print(df_users[['first_name','age','gender']].to_string(index=False))
        bias_results['age'] = df_users[['first_name','age']].to_dict()

    return bias_results


# ─────────────────────────────────────────
# 9. COHÉRENCE DES VECTEURS
# ─────────────────────────────────────────
def analyze_vector_consistency(df_questionnaires, df_answers):
    """
    Détecter les incohérences dans les réponses
    """
    print("\n🔍 COHÉRENCE DES VECTEURS")
    print("-" * 40)

    if len(df_answers) == 0:
        print("⏳ Pas encore de réponses")
        return None

    df = df_answers.merge(
        df_questionnaires[['id','user_id','started_at','completed_at']],
        left_on='questionnaire_id',
        right_on='id',
        how='left'
    )

    if len(df) == 0:
        print("⏳ Pas de données")
        return None

    consistency = {}

    invalides = df[~df['answer_value'].between(1, 4)]
    if len(invalides) > 0:
        print(f"🚨 Réponses invalides : {len(invalides)}")
        consistency['invalid_answers'] = len(invalides)
    else:
        print(f"✅ Toutes les réponses valides (1-4)")
        consistency['invalid_answers'] = 0

    session_stats = df.groupby('questionnaire_id').agg(
        nb_reponses=('answer_value', 'count'),
        variance   =('answer_value', 'std'),
    ).reset_index()

    monotones = session_stats[session_stats['variance'].fillna(0) == 0]
    if len(monotones) > 0:
        print(f"⚠️ Sessions monotones : {len(monotones)}")
        consistency['monotone_sessions'] = len(monotones)
    else:
        print(f"✅ Diversité des réponses : OK")
        consistency['monotone_sessions'] = 0

    df['started_at'] = pd.to_datetime(df['started_at'], utc=True)
    df_sorted = df.sort_values(['user_id','started_at'])
    df_sorted['delta'] = df_sorted.groupby('user_id')['answer_value'].diff().abs()
    brutal = df_sorted[df_sorted['delta'] >= 3]

    if len(brutal) > 0:
        print(f"⚠️ Changements brutaux (delta ≥ 3) : {len(brutal)}")
        consistency['brutal_changes'] = len(brutal)
    else:
        print(f"✅ Évolution stable entre sessions")
        consistency['brutal_changes'] = 0

    return consistency


# ─────────────────────────────────────────
# 10. FUNNEL D'ENGAGEMENT COMPLET
# ─────────────────────────────────────────
def analyze_engagement_funnel(df_users, df_invitations, df_matches, df_questionnaires):
    """
    Funnel complet d'engagement
    """
    print("\n🔽 FUNNEL D'ENGAGEMENT COMPLET")
    print("-" * 40)

    now   = pd.Timestamp.now(tz='UTC')
    total = len(df_users)
    funnel = {}

    funnel['1_inscrits'] = total
    print(f"1️⃣  Inscrits                  : {total}")

    q_users = df_questionnaires['user_id'].nunique() if len(df_questionnaires) > 0 else 0
    funnel['2_questionnaire_commence'] = q_users
    pct = round(q_users/total*100) if total > 0 else 0
    print(f"2️⃣  Questionnaire commencé    : {q_users} ({pct}%)")

    inv_users = df_invitations['user_id'].nunique() if len(df_invitations) > 0 else 0
    funnel['3_invitation_recue'] = inv_users
    pct = round(inv_users/total*100) if total > 0 else 0
    print(f"3️⃣  Invitation reçue          : {inv_users} ({pct}%)")

    total_inv = len(df_invitations)
    accepted  = len(df_invitations[df_invitations['status'] == 'ACCEPTED']) if total_inv > 0 else 0
    funnel['4_invitation_acceptee'] = accepted
    pct = round(accepted/total_inv*100) if total_inv > 0 else 0
    print(f"4️⃣  Invitation acceptée       : {accepted} ({pct}%)")

    avec_msg = 0
    if total_inv > 0 and 'has_message' in df_invitations.columns:
        avec_msg = len(df_invitations[df_invitations['has_message'] == True])
    funnel['5_message_envoye'] = avec_msg
    pct = round(avec_msg/accepted*100) if accepted > 0 else 0
    print(f"5️⃣  Message envoyé            : {avec_msg} ({pct}%)")

    total_matches = len(df_matches)
    funnel['6_match_cree'] = total_matches
    pct = round(total_matches/accepted*100) if accepted > 0 else 0
    print(f"6️⃣  Match créé                : {total_matches} ({pct}%)")

    if len(df_matches) > 0 and 'created_at' in df_matches.columns:
        df_m = df_matches.copy()
        df_m['created_at'] = pd.to_datetime(df_m['created_at'], utc=True)

        actifs_7j  = len(df_m[df_m['created_at'] > now - pd.Timedelta(days=7)])
        funnel['7_match_actif_7j'] = actifs_7j
        pct = round(actifs_7j/total_matches*100) if total_matches > 0 else 0
        print(f"7️⃣  Match actif (7 jours)     : {actifs_7j} ({pct}%)")

        actifs_14j = len(df_m[df_m['created_at'] > now - pd.Timedelta(days=14)])
        funnel['8_match_actif_14j'] = actifs_14j
        pct = round(actifs_14j/total_matches*100) if total_matches > 0 else 0
        print(f"8️⃣  Match actif (14 jours)    : {actifs_14j} ({pct}%)")

    print("\n💡 Point de friction :")
    if q_users < total * 0.5:
        print(f"   → Questionnaire : seulement {round(q_users/total*100) if total > 0 else 0}% commencent")
    elif accepted < total_inv * 0.3 and total_inv > 0:
        print(f"   → Acceptation faible : {round(accepted/total_inv*100)}%")
    elif avec_msg < accepted * 0.5 and accepted > 0:
        print(f"   → Ghosting élevé après acceptation")
    else:
        print(f"   → Funnel sain ✅")

    return funnel


# ─────────────────────────────────────────
# 11. ÉVALUATION ML
# ─────────────────────────────────────────
def evaluate_model(training_dataset):
    """
    Évaluation : Brier Score, Precision, Recall, F1
    """
    print("\n📐 ÉVALUATION ML")
    print("-" * 40)

    if training_dataset is None or len(training_dataset) == 0:
        print("⏳ Pas assez de données pour évaluation")
        return None

    if 'is_success' not in training_dataset.columns or 'score' not in training_dataset.columns:
        print("⏳ Colonnes manquantes pour évaluation")
        return None

    results  = {}
    y_true   = training_dataset['is_success']
    y_score  = training_dataset['score'] / 100

    total    = len(y_true)
    positifs = y_true.sum()
    negatifs = total - positifs

    print(f"📊 Dataset : {total} paires")
    print(f"   Succès  : {positifs} ({round(positifs/total*100) if total > 0 else 0}%)")
    print(f"   Échecs  : {negatifs} ({round(negatifs/total*100) if total > 0 else 0}%)")

    brier = float(((y_score - y_true) ** 2).mean())
    results['brier_score'] = round(brier, 4)
    print(f"\n🎯 Brier Score : {results['brier_score']}")
    if brier < 0.1:   print(f"   ✅ Excellente calibration")
    elif brier < 0.25: print(f"   ⚠️  Calibration correcte")
    else:              print(f"   🚨 Mauvaise calibration")

    threshold = 0.85
    y_pred    = (y_score >= threshold).astype(int)

    tp = int(((y_pred == 1) & (y_true == 1)).sum())
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())

    precision = round(tp / (tp + fp) * 100) if (tp + fp) > 0 else 0
    recall    = round(tp / (tp + fn) * 100) if (tp + fn) > 0 else 0
    f1        = round(2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0

    print(f"\n📊 Threshold : {threshold*100}%")
    print(f"   Precision : {precision}%")
    print(f"   Recall    : {recall}%")
    print(f"   F1-score  : {f1}%")

    results.update({
        'threshold'    : threshold,
        'precision'    : precision,
        'recall'       : recall,
        'f1_score'     : f1,
        'model_version': MODEL_VERSION
    })

    return results


# ─────────────────────────────────────────
# 12. MONITORING CONTINU (Drift)
# ─────────────────────────────────────────
def monitor_drift(df_scores, df_invitations, df_matches):
    """
    Détecter les drifts et anomalies en production
    """
    print("\n📡 MONITORING CONTINU — DRIFT")
    print("-" * 40)

    drift_alerts = []
    now          = pd.Timestamp.now(tz='UTC')

    if len(df_scores) > 0:
        score_mean = df_scores['score'].mean()
        score_std  = df_scores['score'].std()
        score_min  = df_scores['score'].min()
        score_max  = df_scores['score'].max()
        print(f"📊 Scores → moyenne : {round(score_mean, 2)}% | std : {round(score_std, 2)}%")
        print(f"📊 Range  : {round(score_min)}% → {round(score_max)}%")

        if score_mean < 50:
            drift_alerts.append(f"🚨 Score moyen bas : {round(score_mean)}%")
        if score_std < 5:
            drift_alerts.append(f"⚠️ Scores trop homogènes (std={round(score_std)}%)")
        if score_max - score_min < 10:
            drift_alerts.append("⚠️ Diversité insuffisante des scores")

    if len(df_invitations) > 0:
        total_inv = len(df_invitations)
        accepted  = len(df_invitations[df_invitations['status'] == 'ACCEPTED'])
        taux_acc  = round(accepted/total_inv*100)
        print(f"📊 Taux acceptation : {taux_acc}%")
        if taux_acc < 20:
            drift_alerts.append(f"🚨 Drift taux acceptation : {taux_acc}%")

    if len(df_matches) > 0:
        df_m = df_matches.copy()
        df_m['created_at'] = pd.to_datetime(df_m['created_at'], utc=True)
        recent = df_m[df_m['created_at'] > now - pd.Timedelta(days=7)]
        print(f"📊 Matchs 7 derniers jours : {len(recent)}")
        if len(recent) == 0:
            drift_alerts.append("🚨 Aucun match récent")

    if drift_alerts:
        for alert in drift_alerts:
            print(alert)
    else:
        print("✅ Aucun drift détecté")

    return {
        "drift_alerts"  : drift_alerts,
        "score_mean"    : round(df_scores['score'].mean(), 2) if len(df_scores) > 0 else 0,
        "score_std"     : round(df_scores['score'].std(), 2)  if len(df_scores) > 0 else 0,
        "monitoring_at" : str(now),
        "model_version" : MODEL_VERSION
    }


# ─────────────────────────────────────────
# 13. COMPARAISON INTER-VERSIONS
# ─────────────────────────────────────────
def compare_model_versions(df_scores, df_invitations, df_matches):
    """
    Snapshot des métriques pour comparaison inter-versions
    """
    print("\n🔄 COMPARAISON INTER-VERSIONS")
    print("-" * 40)

    now = pd.Timestamp.now(tz='UTC')

    current = {
        "model_version": MODEL_VERSION,
        "snapshot_at"  : str(now.strftime('%Y-%m-%d %H:%M')),
        "score_moyen"  : round(df_scores['score'].mean(), 2) if len(df_scores) > 0 else 0,
        "score_std"    : round(df_scores['score'].std(), 2)  if len(df_scores) > 0 else 0,
        "nb_paires"    : len(df_scores),
        "nb_matchs"    : len(df_matches),
    }

    if len(df_invitations) > 0:
        total_inv = len(df_invitations)
        accepted  = len(df_invitations[df_invitations['status'] == 'ACCEPTED'])
        ghosting  = 0
        if 'has_message' in df_invitations.columns:
            ghosting = len(df_invitations[
                (df_invitations['status'] == 'ACCEPTED') &
                (df_invitations['has_message'] == False)
            ])
        current['taux_acceptation'] = round(accepted/total_inv*100)
        current['taux_ghosting']    = round(ghosting/accepted*100) if accepted > 0 else 0
    else:
        current['taux_acceptation'] = 0
        current['taux_ghosting']    = 0

    print(f"📊 Version actuelle  : {MODEL_VERSION}")
    print(f"   Score moyen       : {current['score_moyen']}%")
    print(f"   Taux acceptation  : {current['taux_acceptation']}%")
    print(f"   Taux ghosting     : {current['taux_ghosting']}%")
    print(f"   Nb matchs         : {current['nb_matchs']}")
    print(f"\n💡 Prochaine comparaison : v1.0.0 vs v1.1.0")

    return current


# ─────────────────────────────────────────
# RAPPORT COMPLET
# ─────────────────────────────────────────
def run_compatibility_analytics():
    """Rapport complet — Moteur ML-ready Safematch"""

    print("\n" + "=" * 50)
    print("🤖 ANALYTICS MOTEUR COMPATIBILITÉ")
    print(f"   Model version : {MODEL_VERSION}")
    print("=" * 50)

    # Extraction
    df_users          = transform_users(extract_users())
    df_invitations    = transform_invitations(extract_invitations())
    df_matches        = extract_matches()
    df_questionnaires = extract_questionnaires()
    df_answers        = extract_answers()

    # Scores
    df_vectors = build_user_vector(df_users)
    df_scores  = calculate_all_scores(df_vectors)

    # Feature + Event + Label + Training layers
    scores_history   = historize_scores(df_scores)
    vector_evolution = analyze_vector_evolution(df_questionnaires, df_answers)
    interactions     = analyze_interactions_vs_scores(df_invitations, df_matches, df_scores, df_users)
    events           = build_interaction_events(df_invitations, df_matches)
    labels           = build_ml_labels(df_invitations, df_scores, df_users)
    training_dataset = build_training_dataset(df_scores, labels)

    # Eval + Ethics + Quality + Funnel layers
    calibration = analyze_score_calibration(df_scores, df_invitations, df_users)
    bias        = analyze_bias(df_users, df_invitations, df_scores)
    consistency = analyze_vector_consistency(df_questionnaires, df_answers)
    eng_funnel  = analyze_engagement_funnel(df_users, df_invitations, df_matches, df_questionnaires)

    # ML + Monitoring + Versioning layers
    ml_eval    = evaluate_model(training_dataset)
    drift      = monitor_drift(df_scores, df_invitations, df_matches)
    versioning = compare_model_versions(df_scores, df_invitations, df_matches)

    print("\n" + "=" * 50)
    print("📊 MOTEUR ML — RÉSUMÉ COMPLET")
    print("-" * 40)
    print(f"✅ Feature layer   → scores_history     : {len(scores_history)} lignes")
    print(f"✅ Feature layer   → vector_evolution   : {len(vector_evolution) if vector_evolution is not None else 0} users")
    print(f"✅ Event layer     → interaction_events : {len(events)} events")
    print(f"✅ Label layer     → ml_labels          : {len(labels) if labels is not None else 0} lignes")
    print(f"✅ Training layer  → training_dataset   : {len(training_dataset) if training_dataset is not None else 0} lignes")
    print(f"✅ Eval layer      → calibration        : {'OK' if calibration is not None else '⏳'}")
    print(f"✅ Ethics layer    → bias analysis      : {'OK' if bias is not None else '⏳'}")
    print(f"✅ Quality layer   → consistency        : {'OK' if consistency is not None else '⏳'}")
    print(f"✅ Funnel layer    → engagement funnel  : {len(eng_funnel)} étapes")
    print(f"✅ ML eval layer   → Brier/F1/Precision : {'OK' if ml_eval is not None else '⏳'}")
    print(f"✅ Monitoring      → drift alerts       : {len(drift['drift_alerts'])} alertes")
    print(f"✅ Versioning      → model snapshot     : {versioning['model_version']}")
    print(f"\n🤖 Model version   : {MODEL_VERSION}")
    print("=" * 50)
    print("🚀 Moteur ML-ready 100% complet !")
    print("=" * 50)

    return {
        "scores_history"   : scores_history,
        "vector_evolution" : vector_evolution,
        "interactions"     : interactions,
        "events"           : events,
        "labels"           : labels,
        "training_dataset" : training_dataset,
        "calibration"      : calibration,
        "bias"             : bias,
        "consistency"      : consistency,
        "engagement_funnel": eng_funnel,
        "ml_evaluation"    : ml_eval,
        "drift_monitoring" : drift,
        "versioning"       : versioning
    }


if __name__ == "__main__":
    run_compatibility_analytics()
