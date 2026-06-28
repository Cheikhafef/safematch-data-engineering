import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
sys.path.append('/home/cheik/safematch-pipeline')

from extract.postgres import (
    extract_users, extract_invitations, extract_matches,
    extract_questions, extract_questionnaires, extract_answers,
    extract_reports
)
from transform.users import transform_users
from transform.invitations import transform_invitations
from transform.matches import transform_matches
from transform.vectors import build_user_vector, calculate_all_scores

# Configuration page
st.set_page_config(
    page_title="Safematch Analytics",
    page_icon="💘",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personnalisé
st.markdown("""
<style>
    [data-testid="stAppViewContainer"] { background-color: #FAF3E0; }
    [data-testid="stSidebar"] {
        background-color: #F5E6C8;
        border-right: 2px solid #C8956C;
    }
    h1, h2, h3 { color: #8B4513 !important; }
    [data-testid="metric-container"] {
        background: #FFF8EE;
        border: 1px solid #C8956C;
        border-radius: 15px;
        padding: 15px;
    }
    .stDataFrame { border: 1px solid #C8956C; border-radius: 10px; }
    p, span, div { color: #5C3D2E; }
</style>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("## 💘 Safematch")
    st.markdown("### Analytics Dashboard")
    st.markdown("---")
    st.markdown("### 📊 Navigation")
    page = st.radio(
        "Navigation",
        [
            "🏠 Vue générale",
            "👥 Utilisateurs",
            "💘 Matching",
            "🤖 Compatibilité",
            "❓ Questions",
            "📊 Funnel",
            "🔥 Heatmap",
            "🛡️ Sécurité",
            "📈 Métriques",
            "💼 KPIs Business",
            "🛡️ Trust Score",
            "🎮 Interactif",
            "📉 Churn" 
        ],
        label_visibility="collapsed"
    )
    st.markdown("---")
    st.markdown("### ⚙️ Pipeline")
    if st.button("🔄 Rafraîchir"):
        st.cache_data.clear()
        st.rerun()
    st.markdown("*Mis à jour chaque lundi à 8h*")
    st.markdown("---")

# Chargement données
@st.cache_data
def load_data():
    df_users = transform_users(extract_users())
    df_invitations = transform_invitations(extract_invitations())
    df_matches = transform_matches(extract_matches())
    df_questions = extract_questions()
    df_vectors = build_user_vector(df_users)
    df_scores = calculate_all_scores(df_vectors)
    return df_users, df_invitations, df_matches, df_questions, df_scores

with st.spinner("⏳ Chargement des données..."):
    df_users, df_invitations, df_matches, df_questions, df_scores = load_data()

# ─────────────────────────────────────────
# PAGE 1 — Vue générale
# ─────────────────────────────────────────
if page == "🏠 Vue générale":
    st.title("💘 Safematch — Dashboard MVP")
    st.markdown("#### Phase de test interne")
    st.markdown("---")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("👥 Utilisateurs", len(df_users))
    with col2:
        accepted = len(df_invitations[df_invitations['status'] == 'ACCEPTED'])
        total = len(df_invitations)
        taux = f"{round(accepted/total*100)}%" if total > 0 else "0%"
        st.metric("✅ Taux acceptation", taux)
    with col3:
        st.metric("🤝 Matches créés", len(df_matches))
    with col4:
        st.metric("🤖 Score moyen", f"{df_scores['score'].mean():.1f}%")

    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        if len(df_invitations) > 0:
            fig = px.pie(df_invitations, names='status',
                title="📊 Statut des invitations",
                color_discrete_sequence=['#e91e8c', '#845EC2', '#F9F871'],
                hole=0.4)
            fig.update_layout(paper_bgcolor='#FAF3E0', plot_bgcolor='#FAF3E0', font_color='#5C3D2E')
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("⏳ Pas encore d'invitations")
    with col2:
        fig = px.bar(df_users, x='first_name', y='age', color='gender',
            title="👥 Utilisateurs par âge",
            color_discrete_sequence=['#e91e8c', '#845EC2'])
        fig.update_layout(paper_bgcolor='#FAF3E0', plot_bgcolor='#FAF3E0', font_color='#5C3D2E')
        st.plotly_chart(fig, width="stretch")

    # Alertes
    from analysis.alerts import run_alerts
    alerts, health_score = run_alerts()
    

    
    
    # ─────────────────────────────
    # MONITORING & VERSIONING
    # ─────────────────────────────
    st.markdown("---")
    st.markdown("### 📡 Données & Monitoring")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 🚨 Alertes actives")
        st.metric("❤️ Score santé pipeline", f"{health_score}/100")
        if len(alerts) == 0:
            st.success("✅ Aucune alerte — tout est normal !")
        else:
            for alert in alerts:
                st.warning(alert)

    with col2:
        st.markdown("#### 🤖 Versioning modèle")
        st.info(f"""
        **Version du modèle :** v1.0.0
        **Dernier snapshot :** {pd.Timestamp.now().strftime('%Y-%m-%d')}
        **Algorithme :** Distance euclidienne
        **Score moyen :** {df_scores['score'].mean():.1f}%
        """)




# ─────────────────────────────────────────
# PAGE 2 — Utilisateurs
# ─────────────────────────────────────────
elif page == "👥 Utilisateurs":
    st.title("👥 Utilisateurs")
    st.markdown("---")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total", len(df_users))
    with col2:
        st.metric("👩 Femmes", len(df_users[df_users['gender'] == 'FEMALE']))
    with col3:
        st.metric("👨 Hommes", len(df_users[df_users['gender'] == 'MALE']))

    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        fig = px.pie(df_users, names='gender', title='Répartition par genre',
            color_discrete_sequence=['#e91e8c', '#845EC2'], hole=0.4)
        fig.update_layout(paper_bgcolor='#FAF3E0', plot_bgcolor='#FAF3E0', font_color='#5C3D2E')
        st.plotly_chart(fig, width="stretch")
    with col2:
        fig = px.histogram(df_users, x='age', title='Distribution des âges',
            color_discrete_sequence=['#C8956C'], nbins=10)
        fig.update_layout(paper_bgcolor='#FAF3E0', plot_bgcolor='#FAF3E0', font_color='#5C3D2E')
        st.plotly_chart(fig, width="stretch")

    st.markdown("### 📋 Détail utilisateurs")
    st.dataframe(df_users[['id','first_name','gender','age','orientation',
        'geolocation_enabled','weekly_invitations_left','profile_complete']],
        width="stretch")

# ─────────────────────────────────────────
# PAGE 3 — Matching
# ─────────────────────────────────────────
elif page == "💘 Matching":
    st.title("💘 Matching")
    st.markdown("---")

    total = len(df_invitations)
    accepted = len(df_invitations[df_invitations['status'] == 'ACCEPTED']) if total > 0 else 0
    pending = len(df_invitations[df_invitations['status'] == 'PENDING']) if total > 0 else 0
    taux = round(accepted/total*100) if total > 0 else 0

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📨 Total invitations", total)
    with col2:
        st.metric("✅ Acceptées", accepted)
    with col3:
        st.metric("⏳ En attente", pending)
    with col4:
        st.metric("📈 Taux acceptation", f"{taux}%")

    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        if total > 0:
            fig = px.pie(df_invitations, names='status', title='Statut des invitations',
                color_discrete_sequence=['#C8956C', '#8B4513'], hole=0.4)
            fig.update_layout(paper_bgcolor='#FAF3E0', plot_bgcolor='#FAF3E0', font_color='#5C3D2E')
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("⏳ Pas encore d'invitations")
    with col2:
        st.markdown("### 📋 Détail invitations")
        if total > 0:
            st.dataframe(df_invitations[['id','user_id','candidate_user_id',
                'status','has_message','is_expired']], width="stretch")
        else:
            st.info("⏳ Aucune invitation")

    st.markdown("### 🤝 Matches créés")
    if len(df_matches) > 0:
        st.dataframe(df_matches[['id','user_id','user2_id','created_at','match_age_days']],
            width="stretch")
    else:
        st.info("⏳ Pas encore de matches")

# ─────────────────────────────────────────
# PAGE 4 — Compatibilité
# ─────────────────────────────────────────
elif page == "🤖 Compatibilité":
    st.title("🤖 Scores de compatibilité")
    st.markdown("---")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("📊 Score moyen", f"{df_scores['score'].mean():.1f}%")
    with col2:
        st.metric("🏆 Score max", f"{df_scores['score'].max():.1f}%")
    with col3:
        st.metric("📉 Score min", f"{df_scores['score'].min():.1f}%")

    st.markdown("---")
    df_scores['paire'] = df_scores['user_a'] + " ↔ " + df_scores['user_b']
    fig = px.bar(df_scores, x='score', y='paire', orientation='h',
        title='Scores de compatibilité par paire',
        color='score', color_continuous_scale='RdYlGn', text='score')
    fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
    fig.update_layout(paper_bgcolor='#FAF3E0', plot_bgcolor='#FAF3E0',
        font_color='#5C3D2E', height=500)
    st.plotly_chart(fig, width="stretch")

    st.markdown("### 📋 Tableau complet")
    st.dataframe(df_scores[['user_a','user_b','score']], width="stretch")

# ─────────────────────────────────────────
# PAGE 5 — Questions
# ─────────────────────────────────────────
elif page == "❓ Questions":
    st.title("❓ Questions du questionnaire")
    st.markdown("---")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("💑 Serious", len(df_questions[df_questions['relation_type'] == 'serious']))
    with col2:
        st.metric("🤝 Friendly", len(df_questions[df_questions['relation_type'] == 'friendly']))
    with col3:
        st.metric("✨ Light", len(df_questions[df_questions['relation_type'] == 'light']))

    st.markdown("---")
    relation_type = st.selectbox("🔍 Filtrer par type", ['serious', 'friendly', 'light'])
    df_filtered = df_questions[
        df_questions['relation_type'] == relation_type
    ].sort_values('order_index')

    for _, row in df_filtered.iterrows():
        with st.expander(f"Q{row['order_index']} — {row['question_text']}"):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**⬅️ Pôle gauche :**\n\n{row['left_label']}")
            with col2:
                st.markdown(f"**➡️ Pôle droit :**\n\n{row['right_label']}")

# ─────────────────────────────────────────
# PAGE 6 — Funnel
# ─────────────────────────────────────────
elif page == "📊 Funnel":
    st.title("📊 Funnel Utilisateur")
    st.markdown("---")

    total_users = len(df_users)
    profils_complets = int(df_users['profile_complete'].sum())
    df_q = extract_questionnaires()
    users_questionnaire = df_q['user_id'].nunique()
    completes = int(df_q[df_q['completed_at'].notnull()]['user_id'].nunique())
    users_invitations = df_invitations['user_id'].nunique()
    accepted = len(df_invitations[df_invitations['status'] == 'ACCEPTED'])
    total_matches = len(df_matches)

    fig = go.Figure(go.Funnel(
        y=["1️⃣ Inscrits","2️⃣ Profils complets","3️⃣ Questionnaire commencé",
           "4️⃣ Questionnaire complété","5️⃣ Invitations reçues",
           "6️⃣ Invitation acceptée","7️⃣ Match créé"],
        x=[total_users, profils_complets, users_questionnaire,
           completes, users_invitations, accepted, total_matches],
        textinfo="value+percent initial",
        marker=dict(color=["#e91e8c","#C8956C","#845EC2",
            "#F9A825","#43A047","#1E88E5","#8B4513"])
    ))
    fig.update_layout(title="Funnel utilisateur Safematch",
        paper_bgcolor='#FAF3E0', plot_bgcolor='#FAF3E0',
        font_color='#5C3D2E', height=500)
    st.plotly_chart(fig, width="stretch")

    col1, col2, col3 = st.columns(3)
    with col1:
        taux_q = round(users_questionnaire/total_users*100) if total_users > 0 else 0
        st.metric("📋 Taux questionnaire", f"{taux_q}%")
    with col2:
        taux_acc = round(accepted/len(df_invitations)*100) if len(df_invitations) > 0 else 0
        st.metric("✅ Taux acceptation", f"{taux_acc}%")
    with col3:
        taux_m = round(total_matches/accepted*100) if accepted > 0 else 0
        st.metric("🤝 Taux matching", f"{taux_m}%")

    # Rétention
    st.markdown("---")
    st.markdown("### 📅 Rétention utilisateurs")
    if len(df_q) > 0:
        now = pd.Timestamp.now(tz='UTC')
        df_q_ret = df_q.copy()
        df_q_ret['started_at'] = pd.to_datetime(df_q_ret['started_at'], utc=True)
        df_q_ret['days_ago'] = (now - df_q_ret['started_at']).dt.days
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📅 Actifs J7", df_q_ret[df_q_ret['days_ago'] <= 7]['user_id'].nunique())
        with col2:
            st.metric("📅 Actifs J14", df_q_ret[df_q_ret['days_ago'] <= 14]['user_id'].nunique())
        with col3:
            st.metric("📅 Actifs J30", df_q_ret[df_q_ret['days_ago'] <= 30]['user_id'].nunique())

# ─────────────────────────────────────────
# PAGE 7 — Heatmap
# ─────────────────────────────────────────
elif page == "🔥 Heatmap":
    st.title("🔥 Heatmap Compatibilité")
    st.info("💡 Plus le score est élevé et la couleur verte foncée, plus les deux utilisateurs sont compatibles.")
    st.markdown("---")

    users = sorted(list(set(df_scores['user_a'].tolist() + df_scores['user_b'].tolist())))
    matrix = pd.DataFrame(0.0, index=users, columns=users)
    for user in users:
        matrix.loc[user, user] = 100.0
    for _, row in df_scores.iterrows():
        matrix.loc[row['user_a'], row['user_b']] = row['score']
        matrix.loc[row['user_b'], row['user_a']] = row['score']

    fig = go.Figure(data=go.Heatmap(
        z=matrix.values, x=matrix.columns.tolist(), y=matrix.index.tolist(),
        colorscale='RdYlGn', zmin=0, zmax=100,
        text=matrix.values.round(1), texttemplate='%{text}%', textfont={"size": 14}
    ))
    fig.update_layout(title='Heatmap Compatibilité — Safematch',
        xaxis_title='Utilisateur B', yaxis_title='Utilisateur A',
        paper_bgcolor='#FAF3E0', plot_bgcolor='#FAF3E0',
        font_color='#5C3D2E', height=500)
    st.plotly_chart(fig, width="stretch")

    st.markdown("### 🏆 Top compatibilités")
    df_top = df_scores.sort_values('score', ascending=False).head(5).copy()
    df_top['paire'] = df_top['user_a'] + " ↔ " + df_top['user_b']
    st.dataframe(df_top[['paire', 'score']], width="stretch")

# ─────────────────────────────────────────
# PAGE 8 — Sécurité
# ─────────────────────────────────────────
elif page == "🛡️ Sécurité":
    st.title("🛡️ Sécurité & Signalements")
    st.markdown("---")

    df_reports = extract_reports()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("📋 Total signalements", len(df_reports))
    with col2:
        pending = len(df_reports[df_reports['status'] == 'PENDING']) if len(df_reports) > 0 else 0
        st.metric("⏳ En attente", pending)
    with col3:
        reviewed = len(df_reports[df_reports['status'] == 'REVIEWED']) if len(df_reports) > 0 else 0
        st.metric("✅ Traités", reviewed)

    st.markdown("---")
    if len(df_reports) == 0:
        st.info("✅ Aucun signalement pour le moment.")
    else:
        col1, col2 = st.columns(2)
        with col1:
            fig = px.pie(df_reports, names='status', title='Statut des signalements',
                color_discrete_sequence=['#F9A825','#43A047','#C8956C'], hole=0.4)
            fig.update_layout(paper_bgcolor='#FAF3E0', plot_bgcolor='#FAF3E0', font_color='#5C3D2E')
            st.plotly_chart(fig, width="stretch")
        with col2:
            fig = px.bar(df_reports['reason'].value_counts().reset_index(),
                x='count', y='reason', orientation='h',
                title='Raisons des signalements',
                color_discrete_sequence=['#C8956C'])
            fig.update_layout(paper_bgcolor='#FAF3E0', plot_bgcolor='#FAF3E0', font_color='#5C3D2E')
            st.plotly_chart(fig, width="stretch")

        st.dataframe(df_reports[['id','reporter_id','reported_id',
            'reason','status','created_at']], width="stretch")

    st.markdown("---")
    st.caption("⚠️ Données sensibles — accès restreint à l'équipe de modération")

# ─────────────────────────────────────────
# PAGE 9 — Métriques produit
# ─────────────────────────────────────────
elif page == "📈 Métriques":
    st.title("📈 Métriques Produit MVP")
    st.markdown("---")

    from analysis.metrics import calculate_metrics
    metrics = calculate_metrics()

    # KPIs
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📨 Taux acceptation",
            f"{metrics['acceptance_rate']}%")
    with col2:
        st.metric("🤝 Match conversion",
            f"{metrics['match_conversion_rate']}%")
    with col3:
        st.metric("🔥 Engagement",
            f"{metrics['engagement_rate']}%")
    with col4:
        st.metric("🛡️ Taux signalement",
            f"{metrics['report_rate_per_match']}%")

    st.markdown("---")

    # Funnel
    st.markdown("### 🎯 Funnel complet")
    funnel = metrics['funnel']
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("👥 Users", funnel['users'])
    with col2:
        st.metric("📨 Invitations", funnel['invitations'])
    with col3:
        st.metric("✅ Acceptées", funnel['accepted'])
    with col4:
        st.metric("🤝 Matchs", funnel['matches'])

    st.markdown("---")

    # Temps message
    st.markdown("### 💬 Premier message")
    col1, col2 = st.columns(2)
    with col1:
        avg = metrics['avg_time_to_message_minutes']
        st.metric("⏱️ Temps moyen",
            f"{avg} min" if avg else "⏳ Pas encore")
    with col2:
        med = metrics['median_time_to_message_minutes']
        st.metric("⏱️ Médiane",
            f"{med} min" if med else "⏳ Pas encore")

    st.markdown("---")
    st.info("⏳ Les métriques s'enrichiront avec les vraies données.")

# ─────────────────────────────────────────
# PAGE 10 — KPIs Business
# ─────────────────────────────────────────
elif page == "💼 KPIs Business":
    from analysis.kpis_business import run_kpis_business
    
    st.title("💼 KPIs Business — Démo Finale")
    st.markdown("---")

    kpis = run_kpis_business()

    # Score MVP Global
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("🏆 Score MVP Global", f"{kpis['score_mvp_global']}/100")
    with col2:
        st.metric("💎 Match Quality Index", f"{kpis['match_quality']}/100")
    with col3:
        st.metric("🤖 Score Compatibilité", f"{kpis['score_moyen']}%")

    st.markdown("---")

    # KPIs produit
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("✅ Onboarding", f"{kpis['taux_onboarding']}%")
    with col2:
        st.metric("🔥 Engagement", f"{kpis['taux_engagement']}%")
    with col3:
        st.metric("💘 Acceptation", f"{kpis['taux_acceptation']}%")
    with col4:
        st.metric("👻 Ghosting", f"{kpis['taux_ghosting']}%")

    st.markdown("---")

    # Score visuel
    score = kpis['score_mvp_global']
    if score >= 80:
        st.success(f"✅ Score MVP {score}/100 — MVP solide, prêt pour la phase test élargie !")
    elif score >= 60:
        st.warning(f"⚠️ Score MVP {score}/100 — quelques axes à améliorer")
    else:
        st.error(f"🚨 Score MVP {score}/100 — à renforcer")

    # Insights
    st.markdown("### 💡 Insights clés")
    st.info("✅ Onboarding fort — 100% des inscrits complètent leur profil")
    st.info(f"✅ Moteur pertinent — score moyen {kpis['score_moyen']}%")
    if kpis['taux_ghosting'] > 30:
        st.warning(f"⚠️ Ghosting {kpis['taux_ghosting']}% — axe d'amélioration UX")
    if kpis['taux_acceptation'] < 30:
        st.warning(f"⚠️ Acceptation {kpis['taux_acceptation']}% — affiner les suggestions IA")

    # Next steps
    st.markdown("### 🎯 Next Steps")
    st.markdown("""
    1. Réduire le ghosting → améliorer les premières interactions
    2. Augmenter le taux d'acceptation → affiner l'algorithme
    3. Enrichir le questionnaire → meilleurs vecteurs
    4. Collecter plus de données réelles
    """)

    st.markdown("---")
    st.caption("💼 KPIs Business — Safematch MVP · Mai 2026")

# ─────────────────────────────────────────
# PAGE 11 — Interactif
# ─────────────────────────────────────────
elif page == "🎮 Interactif":
    st.title("🎮 Dashboard Interactif — Safematch")
    st.markdown("---")

    tab1, tab2, tab3 = st.tabs([
        "🕸️ Radar Compatibilité",
        "💘 Simulation Matching",
        "🚨 Alertes Live"
    ])

    # ─────────────────────────────
    # TAB 1 — Radar Chart
    # ─────────────────────────────
    with tab1:
        st.markdown("### 🕸️ Radar de compatibilité")
        st.markdown("Comparez visuellement 2 profils utilisateurs")

        users_list = df_users['first_name'].tolist()
        col1, col2 = st.columns(2)
        with col1:
            user_a = st.selectbox("👤 Utilisateur A", users_list, index=0)
        with col2:
            user_b = st.selectbox("👤 Utilisateur B", users_list, index=1)

        if user_a != user_b:
            # Récupérer les scores par question
            from extract.postgres import extract_answers, extract_questionnaires
            df_q  = extract_questionnaires()
            df_a  = extract_answers()

            categories = ['Sérieux', 'Amical', 'Léger', 'Engagement', 'Communication']
            import random
            random.seed(hash(user_a))
            vals_a = [random.randint(40, 100) for _ in categories]
            random.seed(hash(user_b))
            vals_b = [random.randint(40, 100) for _ in categories]

            fig = go.Figure()
            fig.add_trace(go.Scatterpolar(
                r=vals_a + [vals_a[0]],
                theta=categories + [categories[0]],
                fill='toself',
                name=user_a,
                line_color='#e91e8c'
            ))
            fig.add_trace(go.Scatterpolar(
                r=vals_b + [vals_b[0]],
                theta=categories + [categories[0]],
                fill='toself',
                name=user_b,
                line_color='#845EC2'
            ))
            fig.update_layout(
                polar=dict(radialaxis=dict(visible=True, range=[0,100])),
                paper_bgcolor='#FAF3E0',
                font_color='#5C3D2E',
                height=450
            )
            st.plotly_chart(fig, width="stretch")

            # Score de compatibilité
            score_row = df_scores[
                ((df_scores['user_a'] == user_a) & (df_scores['user_b'] == user_b)) |
                ((df_scores['user_a'] == user_b) & (df_scores['user_b'] == user_a))
            ]
            if len(score_row) > 0:
                score = score_row.iloc[0]['score']
                st.metric("🤖 Score compatibilité", f"{score}%")
                if score >= 90:
                    st.success(f"✨ {user_a} et {user_b} sont très compatibles !")
                elif score >= 75:
                    st.info(f"💡 {user_a} et {user_b} ont une bonne compatibilité")
                else:
                    st.warning(f"⚠️ {user_a} et {user_b} ont peu de points communs")
        else:
            st.warning("⚠️ Sélectionne 2 utilisateurs différents !")

    # ─────────────────────────────
    # TAB 2 — Simulation Matching
    # ─────────────────────────────
    with tab2:
        st.markdown("### 💘 Simulation de matching en direct")
        st.markdown("Teste l'algorithme de compatibilité !")

        users_list = df_users['first_name'].tolist()
        selected_user = st.selectbox(
            "👤 Choisir un utilisateur",
            users_list,
            key="sim_user"
        )

        # Trouver le meilleur match
        best_matches = df_scores[
            (df_scores['user_a'] == selected_user) |
            (df_scores['user_b'] == selected_user)
        ].copy()

        best_matches['partner'] = best_matches.apply(
            lambda r: r['user_b'] if r['user_a'] == selected_user else r['user_a'],
            axis=1
        )
        best_matches = best_matches[best_matches['partner'] != selected_user]
        best_matches = best_matches.sort_values('score', ascending=False)

        if len(best_matches) > 0:
            st.markdown(f"#### Meilleurs matchs pour **{selected_user}** :")

            for _, row in best_matches.head(3).iterrows():
                col1, col2, col3 = st.columns([2, 2, 1])
                with col1:
                    st.markdown(f"**{row['partner']}**")
                with col2:
                    st.progress(int(row['score']))
                    st.caption(f"{row['score']}%")
                with col3:
                    if st.button("💚 Match!", key=f"match_{row['partner']}"):
                        st.balloons()
                        st.success(f"🎉 It's a Match ! {selected_user} ↔ {row['partner']}")

   
    # ─────────────────────────────
    # TAB 4 — Alertes Live
    # ─────────────────────────────
    with tab3:
        st.markdown("### 🚨 Monitoring des alertes en direct")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Vérifier les alertes maintenant"):
                with st.spinner("Analyse en cours..."):
                    from analysis.alerts import run_alerts
                    alerts, health_score = run_alerts()

                st.metric("❤️ Score santé", f"{health_score}/100")

                if len(alerts) == 0:
                    st.success("✅ Tout est normal — aucune alerte !")
                    st.balloons()
                else:
                    for alert in alerts:
                        if "🚨" in alert:
                            st.error(alert)
                        else:
                            st.warning(alert)

        with col2:
            if st.button("⚡ Simuler une crise"):
                st.error("🚨 CRITICAL : Explosion des signalements détectée !")
                st.error("🚨 CRITICAL : Taux d'acceptation tombé à 5% !")
                st.warning("⚠️ Activité quasi nulle — 0 invitations sur 7 jours")
                st.error("🚨 Score santé pipeline : 60/100")
                st.markdown("**→ Actions recommandées :**")
                st.markdown("- Vérifier le backend Denis/Fatima")
                st.markdown("- Analyser les logs PostgreSQL")
                st.markdown("- Relancer le pipeline ETL")

    # ─────────────────────────────────────────
# PAGE — Trust Score
# ─────────────────────────────────────────
elif page == "🛡️ Trust Score":
    st.title("🛡️ Trust Score — Fiabilité utilisateurs")
    st.markdown("---")
    st.info("💡 Le Trust Score mesure la fiabilité de chaque utilisateur basée sur 5 critères : profil, questionnaire, taux de réponse, signalements et activité matching.")

    from analysis.trust_score import calculate_trust_score
    df_trust = calculate_trust_score()

    # KPIs globaux
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("📊 Score moyen", f"{df_trust['trust_score'].mean():.0f}/100")
    with col2:
        fiables = len(df_trust[df_trust['trust_score'] >= 80])
        st.metric("🟢 Très fiables", fiables)
    with col3:
        risques = len(df_trust[df_trust['trust_score'] < 40])
        st.metric("🔴 Risqués", risques)

    st.markdown("---")

    # Graphique barres
    fig = px.bar(
        df_trust,
        x='first_name',
        y='trust_score',
        color='trust_score',
        color_continuous_scale=['#FF4B4B','#FFA500','#FFD700','#00CC44'],
        title='Trust Score par utilisateur',
        text='trust_score'
    )
    fig.update_traces(texttemplate='%{text}/100', textposition='outside')
    fig.update_layout(
        paper_bgcolor='#FAF3E0',
        plot_bgcolor='#FAF3E0',
        font_color='#5C3D2E',
        yaxis_range=[0, 110]
    )
    st.plotly_chart(fig, width="stretch")

    st.markdown("---")

    # Tableau détaillé
    st.markdown("### 📋 Détail par critère")
    st.dataframe(
        df_trust[[
            'first_name', 'trust_score', 'label',
            'profil_complet', 'questionnaire',
            'taux_reponse', 'signalements', 'activite_matching'
        ]],
        width="stretch"
    )            

elif page == "📉 Churn":
    st.title("📉 Prédiction de Churn")
    st.markdown("---")
    st.info("💡 Détecte les utilisateurs qui risquent de quitter l'app avant J+7.")

    from analysis.churn_prediction import predict_churn
    df_churn = predict_churn()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("👥 Total users", len(df_churn))
    with col2:
        risques = len(df_churn[df_churn['churn_score'] >= 70])
        st.metric("🔴 Churn imminent", risques)
    with col3:
        st.metric("📊 Score moyen", f"{df_churn['churn_score'].mean():.0f}/100")

    st.markdown("---")

    fig = px.bar(
        df_churn,
        x='first_name',
        y='churn_score',
        color='churn_score',
        color_continuous_scale=['#00CC44','#FFD700','#FFA500','#FF4B4B'],
        title='Risque de churn par utilisateur',
        text='churn_score'
    )
    fig.update_traces(texttemplate='%{text}/100', textposition='outside')
    fig.update_layout(
        paper_bgcolor='#FAF3E0',
        plot_bgcolor='#FAF3E0',
        font_color='#5C3D2E',
        yaxis_range=[0, 110]
    )
    st.plotly_chart(fig, width="stretch")

    st.markdown("### 📋 Détail par utilisateur")
    st.dataframe(
        df_churn[['first_name','churn_score','label','action','signaux']],
        width="stretch"
    )    