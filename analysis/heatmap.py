# analysis/heatmap.py
import sys
sys.path.append('/home/cheik/safematch-pipeline')

import pandas as pd
import plotly.graph_objects as go
from extract.postgres import extract_users
from transform.users import transform_users
from transform.vectors import build_user_vector, calculate_all_scores

def heatmap_compatibilite():
    """Générer une heatmap des scores de compatibilité"""

    # Extraction et transformation
    df_users = transform_users(extract_users())
    df_vectors = build_user_vector(df_users)
    df_scores = calculate_all_scores(df_vectors)

    # Liste des utilisateurs uniques
    users = list(set(
        df_scores['user_a'].tolist() + 
        df_scores['user_b'].tolist()
    ))
    users.sort()

    # Construire la matrice
    matrix = pd.DataFrame(0.0, index=users, columns=users)

    # Remplir la diagonale à 100%
    for user in users:
        matrix.loc[user, user] = 100.0

    # Remplir les scores
    for _, row in df_scores.iterrows():
        matrix.loc[row['user_a'], row['user_b']] = row['score']
        matrix.loc[row['user_b'], row['user_a']] = row['score']

    # Créer la heatmap
    fig = go.Figure(data=go.Heatmap(
        z=matrix.values,
        x=matrix.columns.tolist(),
        y=matrix.index.tolist(),
        colorscale='RdYlGn',
        zmin=0,
        zmax=100,
        text=matrix.values.round(1),
        texttemplate='%{text}%',
        textfont={"size": 14},
        hoverongaps=False
    ))

    fig.update_layout(
        title='🤖 Heatmap Compatibilité — Safematch',
        xaxis_title='Utilisateur B',
        yaxis_title='Utilisateur A',
        paper_bgcolor='#FAF3E0',
        plot_bgcolor='#FAF3E0',
        font_color='#5C3D2E',
        width=700,
        height=600
    )

    fig.write_html("analysis/heatmap_compatibilite.html")
    print("✅ Heatmap sauvegardée : analysis/heatmap_compatibilite.png")
    

if __name__ == "__main__":
    heatmap_compatibilite()
