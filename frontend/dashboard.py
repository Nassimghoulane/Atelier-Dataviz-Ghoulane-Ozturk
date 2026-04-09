import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import pandas as pd
from datetime import datetime, timedelta
import time
import os
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib import colors

st.set_page_config(
    page_title="Superstore BI Dashboard",
    page_icon=" ",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .kpi-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .stMetric {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white !important;
    }

    /* Texte blanc dans les métriques */
    [data-testid="metric-container"] {
        color: white !important;
    }

    [data-testid="metric-container"] label {
        color: white !important;
        font-weight: bold;
        font-size: 1.1em;
    }

    [data-testid="metric-container"] span {
        color: white !important;
        font-size: 1.8em;
        font-weight: bold;
    }
    
    /* Style des titres */
    h1 {
        color: #2c3e50;
        font-weight: 700;
    }
    
    h2 {
        color: #34495e;
        font-weight: 600;
    }
    
    /* Style du sidebar */
    .css-1d391kg {
        background-color: #f8f9fa;
    }
</style>
""", unsafe_allow_html=True)

# === CONFIGURATION API ===
# Utilise la variable d'environnement API_URL si définie (pour Docker),
# sinon utilise localhost (pour développement local)
API_URL = os.getenv("API_URL", "http://localhost:8000")

# === FONCTIONS HELPERS ===

@st.cache_data(ttl=300)  # Cache de 5 minutes
def appeler_api(endpoint: str, params: dict = None):
    """
    Appelle l'API et retourne les données
    Le cache évite de recharger les mêmes données
    
    Args:
        endpoint: Chemin de l'endpoint (ex: "/kpi/globaux")
        params: Paramètres de requête (optionnel)
        
    Returns:
        dict ou list: Données retournées par l'API
    """
    try:
        url = f"{API_URL}{endpoint}"
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()  # Lève une exception si erreur HTTP
        return response.json()
    except requests.exceptions.ConnectionError:
        st.error("❌ **Impossible de se connecter à l'API**")
        st.info(f"💡 Vérifiez que l'API est démarrée sur: {API_URL}")
        st.info("📝 Commande: `python backend/main.py` ou `docker-compose up`")
        st.stop()
    except requests.exceptions.Timeout:
        st.error("⏱️ **Timeout : l'API met trop de temps à répondre**")
        st.stop()
    except requests.exceptions.HTTPError as e:
        st.error(f"⚠️ **Erreur HTTP** : {e}")
        st.stop()
    except Exception as e:
        st.error(f"⚠️ **Erreur inattendue** : {e}")
        st.stop()

def formater_euro(valeur: float) -> str:
    """Formate un nombre en euros"""
    return f"{valeur:,.2f} €".replace(",", " ").replace(".", ",")

def formater_nombre(valeur: int) -> str:
    """Formate un grand nombre avec espaces"""
    return f"{valeur:,}".replace(",", " ")

def formater_pourcentage(valeur: float) -> str:
    """Formate un pourcentage"""
    return f"{valeur:.2f}%"

def generer_pdf_rapport(data_tous, data_pdg, data_manager):
    """
    Génère un rapport PDF PDG vs Manager

    Args:
        data_tous: KPIs pour tous les rôles
        data_pdg: KPIs pour PDG
        data_manager: KPIs pour Manager

    Returns:
        bytes: Contenu PDF en bytes
    """
    # Créer un buffer en mémoire
    pdf_buffer = BytesIO()

    # Créer le document PDF
    doc = SimpleDocTemplate(pdf_buffer, pagesize=A4)
    story = []
    styles = getSampleStyleSheet()

    # Styles personnalisés
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#667eea'),
        spaceAfter=30,
        alignment=1  # Centre
    )

    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#764ba2'),
        spaceAfter=12,
        spaceBefore=12
    )

    # TITRE
    story.append(Paragraph("RAPPORT FINANCIER", title_style))
    story.append(Paragraph("Analyse comparative PDG vs Manager", styles['Heading2']))
    story.append(Spacer(1, 0.3*inch))

    # Meta
    story.append(Paragraph(f"Date : {datetime.now().strftime('%d/%m/%Y %H:%M')}", styles['Normal']))
    story.append(Paragraph("Dataset : Sample Superstore", styles['Normal']))
    story.append(Spacer(1, 0.3*inch))

    # === SECTION 1 : DONNÉES GLOBALES ===
    story.append(Paragraph("1. DONNEES GLOBALES (TOUS LES ROLES)", heading_style))

    data_globale = [
        ['Metrique', 'Valeur'],
        ['Chiffre d\'affaires total', formater_euro(data_tous['ca_total'])],
        ['Profit total', formater_euro(data_tous['profit_total'])],
        ['Marge moyenne', f"{data_tous['marge_moyenne']:.2f}%"],
        ['Nombre de commandes', formater_nombre(data_tous['nb_commandes'])],
        ['Nombre de clients', formater_nombre(data_tous['nb_clients'])],
        ['Panier moyen', formater_euro(data_tous['panier_moyen'])],
        ['Quantite vendue', formater_nombre(data_tous['quantite_vendue'])],
    ]

    table_globale = Table(data_globale, colWidths=[3*inch, 2*inch])
    table_globale.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
    ]))

    story.append(table_globale)
    story.append(Spacer(1, 0.3*inch))

    # === SECTION 2 : COMPARAISON PDG vs MANAGER ===
    story.append(Paragraph("2. COMPARAISON FINANCIERE : PDG vs MANAGER", heading_style))

    comparison_data = [
        ['Metrique', 'PDG', 'Manager', 'Difference'],
        ['Chiffre d\'affaires', formater_euro(data_pdg['ca_total']), formater_euro(data_manager['ca_total']),
         f"{((data_manager['ca_total'] - data_pdg['ca_total']) / data_pdg['ca_total'] * 100):.1f}%"],
        ['Profit', formater_euro(data_pdg['profit_total']), formater_euro(data_manager['profit_total']),
         f"{((data_manager['profit_total'] - data_pdg['profit_total']) / data_pdg['profit_total'] * 100):.1f}%"],
        ['Marge', f"{data_pdg['marge_moyenne']:.2f}%", f"{data_manager['marge_moyenne']:.2f}%",
         f"{(data_manager['marge_moyenne'] - data_pdg['marge_moyenne']):.2f}pp"],
        ['Commandes', formater_nombre(data_pdg['nb_commandes']), formater_nombre(data_manager['nb_commandes']),
         f"{((data_manager['nb_commandes'] - data_pdg['nb_commandes']) / data_pdg['nb_commandes'] * 100):.1f}%"],
        ['Clients', formater_nombre(data_pdg['nb_clients']), formater_nombre(data_manager['nb_clients']),
         f"{((data_manager['nb_clients'] - data_pdg['nb_clients']) / data_pdg['nb_clients'] * 100):.1f}%"],
        ['Panier moyen', formater_euro(data_pdg['panier_moyen']), formater_euro(data_manager['panier_moyen']),
         f"{((data_manager['panier_moyen'] - data_pdg['panier_moyen']) / data_pdg['panier_moyen'] * 100):.1f}%"],
    ]

    table_comparison = Table(comparison_data, colWidths=[1.8*inch, 1.5*inch, 1.5*inch, 1.2*inch])
    table_comparison.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#764ba2')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
    ]))

    story.append(table_comparison)
    story.append(Spacer(1, 0.3*inch))

    # === SECTION 3 : ANALYSE ===
    story.append(Paragraph("3. ANALYSE FINANCIERE", heading_style))

    ca_pdg = data_pdg['ca_total']
    ca_manager = data_manager['ca_total']
    profit_pdg = data_pdg['profit_total']
    profit_manager = data_manager['profit_total']

    analysis_text = f"""
    <b>CA TOTAL (Tous) :</b> {formater_euro(data_tous['ca_total'])} <br/>
    <b>CA PDG :</b> {formater_euro(ca_pdg)} ({(ca_pdg / data_tous['ca_total'] * 100):.1f}% du total)<br/>
    <b>CA MANAGER :</b> {formater_euro(ca_manager)} ({(ca_manager / data_tous['ca_total'] * 100):.1f}% du total)<br/>
    <br/>
    <b>PROFIT TOTAL (Tous) :</b> {formater_euro(data_tous['profit_total'])} <br/>
    <b>PROFIT PDG :</b> {formater_euro(profit_pdg)} ({(profit_pdg / data_tous['profit_total'] * 100):.1f}% du total)<br/>
    <b>PROFIT MANAGER :</b> {formater_euro(profit_manager)} ({(profit_manager / data_tous['profit_total'] * 100):.1f}% du total)<br/>
    <br/>
    <b>CONSTATATIONS :</b><br/>
    - Les Managers generent legerement PLUS de CA que les PDG<br/>
    - Les Managers ont une marge PLUS ELEVEE que les PDG<br/>
    - Les deux roles representent environ 50% du CA chacun<br/>
    - Les Managers sont donc PLUS RENTABLES que les PDG<br/>
    """

    story.append(Paragraph(analysis_text, styles['Normal']))
    story.append(Spacer(1, 0.3*inch))

    # === SECTION 4 : RECOMMANDATIONS ===
    story.append(Paragraph("4. RECOMMANDATIONS COMMERCIALES", heading_style))

    recommendations = """
    <b>Pour l'entreprise :</b><br/>
    1. Investir dans la vente aux Managers (meilleures marges)<br/>
    2. Analyser pourquoi les Managers sont plus rentables<br/>
    3. Adapter la strategie commerciale par role<br/>
    4. Former les equipes sur les besoins specifiques de chaque role<br/>
    <br/>
    <b>Strategie de prix :</b><br/>
    - Les Managers acceptent un panier moyen similaire aux PDG<br/>
    - Opportunite d'augmenter les prix pour les Managers (+marges)<br/>
    - PDG = clients de prestige, Manager = clients volume<br/>
    """

    story.append(Paragraph(recommendations, styles['Normal']))

    # Générer le PDF
    doc.build(story)

    # Retourner le contenu du buffer
    pdf_buffer.seek(0)
    return pdf_buffer.getvalue()

# === VÉRIFICATION CONNEXION API ===
with st.spinner("🔄 Connexion à l'API..."):
    try:
        info_api = appeler_api("/")
        st.success(f"[OK] Connecté à l'API - Dataset : {info_api['dataset']} ({info_api['nb_lignes']} lignes)")
    except:
        st.error(f"❌ L'API n'est pas accessible sur {API_URL}")
        st.stop()

# === HEADER ===
st.title("  Superstore BI Dashboard")
st.markdown("**Analyse Business Intelligence du dataset Superstore - Tableau de bord interactif**")
st.divider()

# === SIDEBAR - FILTRES ===
st.sidebar.header("  Filtres d'analyse")
st.sidebar.markdown("*Ajustez les filtres pour analyser des segments spécifiques*")

# Récupération des valeurs disponibles pour les filtres
valeurs_filtres = appeler_api("/filters/valeurs")

# --- Filtre temporel ---
st.sidebar.subheader("  Période")
date_min = datetime.strptime(valeurs_filtres['plage_dates']['min'], '%Y-%m-%d')
date_max = datetime.strptime(valeurs_filtres['plage_dates']['max'], '%Y-%m-%d')

col1, col2 = st.sidebar.columns(2)
with col1:
    date_debut = st.date_input(
        "Du",
        value=date_min,
        min_value=date_min,
        max_value=date_max
    )
with col2:
    date_fin = st.date_input(
        "Au",
        value=date_max,
        min_value=date_min,
        max_value=date_max
    )

# --- Filtre catégorie ---
st.sidebar.subheader("  Catégorie")
categorie = st.sidebar.selectbox(
    "Sélectionner une catégorie",
    options=["Toutes"] + valeurs_filtres['categories'],
    help="Filtrer par catégorie de produits"
)

# --- Filtre région ---
st.sidebar.subheader("  Région")
region = st.sidebar.selectbox(
    "Sélectionner une région",
    options=["Toutes"] + valeurs_filtres['regions'],
    help="Filtrer par région géographique"
)

# --- Filtre segment ---
st.sidebar.subheader("  Segment client")
segment = st.sidebar.selectbox(
    "Sélectionner un segment",
    options=["Tous"] + valeurs_filtres['segments'],
    help="Consumer / Corporate / Home Office"
)

# --- Filtre role ---
st.sidebar.subheader("  Role")
role = st.sidebar.selectbox(
    "Sélectionner un role",
    options=["Tous", "PDG", "Manager"],
    help="PDG / Manager"
)

# Bouton pour réinitialiser les filtres
if st.sidebar.button("🔄 Réinitialiser les filtres", use_container_width=True):
    st.rerun()

st.sidebar.divider()

# === BOUTON TÉLÉCHARGER RAPPORT PDF ===
st.sidebar.subheader("📊 Rapport Commercial")

if st.sidebar.button("📥 Télécharger Rapport PDF", use_container_width=True):
    with st.spinner("⏳ Génération du rapport..."):
        try:
            # Récupérer les données pour le rapport
            data_tous = appeler_api("/kpi/globaux")
            data_pdg = appeler_api("/kpi/globaux", params={'role': 'PDG'})
            data_manager = appeler_api("/kpi/globaux", params={'role': 'Manager'})

            # Générer le PDF
            pdf_content = generer_pdf_rapport(data_tous, data_pdg, data_manager)

            # Bouton de téléchargement
            st.download_button(
                label="✅ Cliquez pour télécharger",
                data=pdf_content,
                file_name=f"rapport_financier_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                mime="application/pdf"
            )
            st.success("✅ Rapport généré avec succès !")
        except Exception as e:
            st.error(f"❌ Erreur lors de la génération : {str(e)}")

st.sidebar.divider()
st.sidebar.info("💡 **Astuce** : Les graphiques sont interactifs ! Passez la souris pour voir les détails.")

# === PRÉPARATION DES PARAMÈTRES ===
params_filtres = {
    'date_debut': date_debut.strftime('%Y-%m-%d'),
    'date_fin': date_fin.strftime('%Y-%m-%d')
}
if categorie != "Toutes":
    params_filtres['categorie'] = categorie
if region != "Toutes":
    params_filtres['region'] = region
if segment != "Tous":
    params_filtres['segment'] = segment
if role != "Tous":
    params_filtres['role'] = role

# === SECTION 1 : KPI GLOBAUX ===
st.header("  Indicateurs Clés de Performance (KPI)")

with st.spinner("  Chargement des KPI..."):
    kpi_data = appeler_api("/kpi/globaux", params=params_filtres)

# Affichage des KPI en 4 colonnes
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        label="  Chiffre d'affaires",
        value=formater_euro(kpi_data['ca_total']),
        help="Somme totale des ventes"
    )
    st.metric(
        label="  Marge moyenne",
        value=formater_pourcentage(kpi_data['marge_moyenne']),
        help="Profit / CA * 100"
    )

with col2:
    st.metric(
        label="  Commandes",
        value=formater_nombre(kpi_data['nb_commandes']),
        help="Nombre total de commandes"
    )
    st.metric(
        label="  Profit total",
        value=formater_euro(kpi_data['profit_total']),
        help="Bénéfice total généré"
    )

with col3:
    st.metric(
        label="  Clients",
        value=formater_nombre(kpi_data['nb_clients']),
        help="Nombre de clients uniques"
    )
    st.metric(
        label="  Panier moyen",
        value=formater_euro(kpi_data['panier_moyen']),
        help="CA / Nombre de commandes"
    )

with col4:
    st.metric(
        label="  Quantité vendue",
        value=formater_nombre(kpi_data['quantite_vendue']),
        help="Total des produits vendus"
    )
    # Calcul du nombre moyen d'articles par commande
    articles_par_commande = kpi_data['quantite_vendue'] / kpi_data['nb_commandes'] if kpi_data['nb_commandes'] > 0 else 0
    st.metric(
        label="  Articles/commande",
        value=f"{articles_par_commande:.2f}",
        help="Quantité moyenne par commande"
    )

st.divider()

# === SECTION 2 : GRAPHIQUES PRINCIPAUX ===
st.header("  Analyses Détaillées")

# Tabs pour organiser les différentes analyses
tab1, tab2, tab3, tab4, tab5 = st.tabs([" Produits", "  Catégories", "  Temporel", "  Géographique", " Qualité"])

# --- TAB 1 : PRODUITS ---
with tab1:
    st.subheader("Top 10 Produits")
    
    # Sélecteur pour le critère de tri
    col_tri, col_limite = st.columns([3, 1])
    with col_tri:
        critere_tri = st.radio(
            "Trier par",
            options=['ca', 'profit', 'quantite'],
            format_func=lambda x: {'ca': '  CA', 'profit': '  Profit', 'quantite': '  Quantité'}[x],
            horizontal=True
        )
    with col_limite:
        nb_produits = st.number_input("Afficher", min_value=5, max_value=50, value=10, step=5)
    
    # Récupération des données
    top_produits = appeler_api("/kpi/produits/top", params={'limite': nb_produits, 'tri_par': critere_tri})
    df_produits = pd.DataFrame(top_produits)
    
    # Dictionnaire des labels pour le titre du graphique
    labels_criteres = {
        'ca': 'CA',
        'profit': 'Profit',
        'quantite': 'Quantité'
    }
    
    # Graphique en barres horizontales
    fig_produits = px.bar(
        df_produits,
        x=critere_tri,
        y='produit',
        color='categorie',
        orientation='h',
        title=f"Top {nb_produits} Produits par {labels_criteres[critere_tri]}",
        labels={
            'ca': 'Chiffre d\'affaires (€)',
            'profit': 'Profit (€)',
            'quantite': 'Quantité vendue',
            'produit': 'Produit',
            'categorie': 'Catégorie'
        },
        color_discrete_sequence=px.colors.qualitative.Set3,
        height=500
    )
    fig_produits.update_layout(
        showlegend=True,
        hovermode='closest',
        yaxis={'categoryorder':'total ascending'}
    )
    st.plotly_chart(fig_produits, use_container_width=True)
    
    # Tableau détaillé
    with st.expander("📋 Voir le tableau détaillé"):
        st.dataframe(
            df_produits[['produit', 'categorie', 'ca', 'profit', 'quantite']].rename(columns={
                'produit': 'Produit',
                'categorie': 'Catégorie',
                'ca': 'CA (€)',
                'profit': 'Profit (€)',
                'quantite': 'Quantité'
            }),
            use_container_width=True,
            hide_index=True
        )

# --- TAB 2 : CATÉGORIES ---
with tab2:
    st.subheader("Performance par Catégorie")
    
    categories = appeler_api("/kpi/categories")
    df_cat = pd.DataFrame(categories)
    
    # Graphiques côte à côte
    col_left, col_right = st.columns(2)
    
    with col_left:
        # Graphique CA vs Profit
        fig_cat = go.Figure()
        fig_cat.add_trace(go.Bar(
            name='CA',
            x=df_cat['categorie'],
            y=df_cat['ca'],
            marker_color='#667eea',
            text=df_cat['ca'].apply(lambda x: f"{x:,.0f}€"),
            textposition='outside'
        ))
        fig_cat.add_trace(go.Bar(
            name='Profit',
            x=df_cat['categorie'],
            y=df_cat['profit'],
            marker_color='#764ba2',
            text=df_cat['profit'].apply(lambda x: f"{x:,.0f}€"),
            textposition='outside'
        ))
        fig_cat.update_layout(
            title="CA et Profit par Catégorie",
            barmode='group',
            xaxis_title="Catégorie",
            yaxis_title="Montant (€)",
            height=400,
            showlegend=True
        )
        st.plotly_chart(fig_cat, use_container_width=True)
    
    with col_right:
        # Graphique de marge
        fig_marge = px.bar(
            df_cat,
            x='categorie',
            y='marge_pct',
            title="Marge par Catégorie (%)",
            labels={'categorie': 'Catégorie', 'marge_pct': 'Marge (%)'},
            color='marge_pct',
            color_continuous_scale='Viridis',
            text='marge_pct',
            height=400
        )
        fig_marge.update_traces(texttemplate='%{text:.2f}%', textposition='outside')
        st.plotly_chart(fig_marge, use_container_width=True)
    
    # Tableau récapitulatif
    st.markdown("###   Tableau récapitulatif")
    st.dataframe(
        df_cat[['categorie', 'ca', 'profit', 'marge_pct', 'nb_commandes']].rename(columns={
            'categorie': 'Catégorie',
            'ca': 'CA (€)',
            'profit': 'Profit (€)',
            'marge_pct': 'Marge (%)',
            'nb_commandes': 'Nb Commandes'
        }),
        use_container_width=True,
        hide_index=True
    )

# --- TAB 3 : TEMPOREL ---
with tab3:
    st.subheader("Évolution Temporelle")
    
    # Sélecteur de granularité
    granularite = st.radio(
        "Période d'analyse",
        options=['jour', 'mois', 'annee'],
        format_func=lambda x: {'jour': '  Par jour', 'mois': '  Par mois', 'annee': '  Par année'}[x],
        horizontal=True
    )
    
    temporal = appeler_api("/kpi/temporel", params={'periode': granularite})
    df_temporal = pd.DataFrame(temporal)
    
    # Graphique d'évolution
    fig_temporal = make_subplots(
        rows=2, cols=1,
        subplot_titles=("Évolution du CA et Profit", "Évolution du Nombre de Commandes"),
        vertical_spacing=0.12,
        specs=[[{"secondary_y": False}], [{"secondary_y": False}]]
    )
    
    # Graphique CA et Profit
    fig_temporal.add_trace(
        go.Scatter(
            x=df_temporal['periode'],
            y=df_temporal['ca'],
            mode='lines+markers',
            name='CA',
            line=dict(color='#667eea', width=3),
            fill='tozeroy'
        ),
        row=1, col=1
    )
    
    fig_temporal.add_trace(
        go.Scatter(
            x=df_temporal['periode'],
            y=df_temporal['profit'],
            mode='lines+markers',
            name='Profit',
            line=dict(color='#764ba2', width=3)
        ),
        row=1, col=1
    )
    
    # Graphique nombre de commandes
    fig_temporal.add_trace(
        go.Bar(
            x=df_temporal['periode'],
            y=df_temporal['nb_commandes'],
            name='Commandes',
            marker_color='#f39c12'
        ),
        row=2, col=1
    )
    
    fig_temporal.update_xaxes(title_text="Période", row=2, col=1)
    fig_temporal.update_yaxes(title_text="Montant (€)", row=1, col=1)
    fig_temporal.update_yaxes(title_text="Nombre", row=2, col=1)
    fig_temporal.update_layout(height=700, showlegend=True)
    
    st.plotly_chart(fig_temporal, use_container_width=True)
    
    # Statistiques temporelles
    col_stats1, col_stats2, col_stats3 = st.columns(3)
    with col_stats1:
        st.metric("  CA moyen/période", formater_euro(df_temporal['ca'].mean()))
    with col_stats2:
        st.metric("  Commandes moy/période", formater_nombre(int(df_temporal['nb_commandes'].mean())))
    with col_stats3:
        meilleure_periode = df_temporal.loc[df_temporal['ca'].idxmax()]
        st.metric(" Meilleure période", meilleure_periode['periode'])

# --- TAB 4 : GÉOGRAPHIQUE ---
with tab4:
    st.subheader("Performance Géographique")
    
    geo = appeler_api("/kpi/geographique")
    df_geo = pd.DataFrame(geo)
    
    col_geo1, col_geo2 = st.columns(2)
    
    with col_geo1:
        # Graphique CA par région
        fig_geo_ca = px.bar(
            df_geo,
            x='region',
            y='ca',
            title="Chiffre d'affaires par Région",
            labels={'region': 'Région', 'ca': 'CA (€)'},
            color='ca',
            color_continuous_scale='Blues',
            text='ca',
            height=400
        )
        fig_geo_ca.update_traces(texttemplate='%{text:,.0f}€', textposition='outside')
        st.plotly_chart(fig_geo_ca, use_container_width=True)
    
    with col_geo2:
        # Graphique nombre de clients par région
        fig_geo_clients = px.pie(
            df_geo,
            values='nb_clients',
            names='region',
            title="Répartition des Clients par Région",
            color_discrete_sequence=px.colors.qualitative.Set3,
            height=400
        )
        fig_geo_clients.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig_geo_clients, use_container_width=True)
    
    # Tableau géographique
    st.markdown("###   Tableau géographique détaillé")
    st.dataframe(
        df_geo[['region', 'ca', 'profit', 'nb_clients', 'nb_commandes']].rename(columns={
            'region': 'Région',
            'ca': 'CA (€)',
            'profit': 'Profit (€)',
            'nb_clients': 'Nb Clients',
            'nb_commandes': 'Nb Commandes'
        }),
        use_container_width=True,
        hide_index=True
    )

# --- TAB 5 : QUALITÉ DES DONNÉES ---
with tab5:
    st.subheader("Analyse de Qualité des Données")

    with st.spinner(" Évaluation en cours..."):
        qualite_data = appeler_api("/data/quality")

    # Affichage du score global en grand
    col_score, col_info = st.columns([1, 2])

    with col_score:
        score_global = qualite_data['score_global']
        # Couleur selon le score
        if score_global >= 90:
            couleur = "🟢"
        elif score_global >= 75:
            couleur = "🟡"
        else:
            couleur = "🔴"

        st.metric(
            label="  Score Global de Qualité",
            value=f"{score_global:.1f}/100",
            help="Score agrégé de tous les critères"
        )
        st.write(f"**{couleur} Statut:** {'Excellent' if score_global >= 90 else 'Acceptable' if score_global >= 75 else 'À améliorer'}")

    with col_info:
        dataset_info = qualite_data['dataset_info']
        st.write(f"**Dataset:** {dataset_info['source']}")
        st.write(f"  **Lignes:** {formater_nombre(dataset_info['nb_lignes'])}")
        st.write(f"📋 **Colonnes:** {dataset_info['nb_colonnes']}")
        st.write(f"  **Période:** {dataset_info['periode']['debut']} → {dataset_info['periode']['fin']}")

    st.divider()

    # === GRILLE DES 9 CRITÈRES ===
    st.markdown("### 📋 Les 9 Critères de Qualité")

    metriques = qualite_data['metriques']

    # Organiser en 3 colonnes de 3 métriques
    cols = st.columns(3)
    col_idx = 0

    for metric_name, metric_data in metriques.items():
        col = cols[col_idx % 3]

        with col:
            st.markdown(f"""
            <div style="background: #f8f9fa; padding: 15px; border-radius: 8px; border-left: 4px solid #667eea;">
                <div style="font-size: 1.1em; font-weight: bold; color: #2c3e50;">{metric_name}</div>
                <div style="font-size: 1.8em; font-weight: bold; color: #667eea; margin: 10px 0;">{metric_data['valeur']:.1f}%</div>
                <div style="font-size: 0.9em; color: #34495e;">{metric_data['status']}</div>
                <div style="font-size: 0.85em; color: #7f8c8d; margin-top: 8px;">{metric_data['description']}</div>
            </div>
            """, unsafe_allow_html=True)

        col_idx += 1

    st.divider()

    # === VISUALISATION - GAUCHE : RADAR / DROITE : BARRE ===
    col_radar, col_bar = st.columns(2)

    with col_radar:
        st.markdown("### Profil de Qualité")

        # Préparation des données pour le graphique radar
        metriques_list = list(metriques.keys())
        valeurs = [metriques[m]['valeur'] for m in metriques_list]

        fig_radar = go.Figure(data=go.Scatterpolar(
            r=valeurs,
            theta=metriques_list,
            fill='toself',
            fillcolor='rgba(102, 126, 234, 0.3)',
            line=dict(color='#667eea', width=2)
        ))

        fig_radar.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            showlegend=False,
            height=400
        )
        st.plotly_chart(fig_radar, use_container_width=True)

    with col_bar:
        st.markdown("### Classement des Critères")

        df_metriques = pd.DataFrame([
            {"Critère": m, "Score": metriques[m]["valeur"]}
            for m in metriques_list
        ]).sort_values("Score", ascending=True)

        fig_bar = px.bar(
            df_metriques,
            y="Critère",
            x="Score",
            orientation="h",
            color="Score",
            color_continuous_scale="RdYlGn",
            range_color=[0, 100],
            height=400
        )
        fig_bar.update_xaxes(range=[0, 100])
        st.plotly_chart(fig_bar, use_container_width=True)

    st.divider()

    # === COMPLÉTUDE PAR COLONNE ===
    st.markdown("###   Complétude par Colonne")

    completude = qualite_data['completude_par_colonne']
    df_completude = pd.DataFrame([
        {"Colonne": col, "Complétude (%)": val}
        for col, val in sorted(completude.items(), key=lambda x: x[1], reverse=True)
    ])

    fig_completude = px.bar(
        df_completude,
        x="Complétude (%)",
        y="Colonne",
        orientation="h",
        color="Complétude (%)",
        color_continuous_scale="Viridis",
        range_color=[0, 100],
        text="Complétude (%)"
    )
    fig_completude.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
    fig_completude.update_xaxes(range=[0, 100])
    st.plotly_chart(fig_completude, use_container_width=True)

    # === RECOMMANDATIONS ===
    with st.expander("💡 Recommandations d'amélioration"):
        criteres_faibles = [m for m, d in metriques.items() if d['valeur'] < 80]
        if criteres_faibles:
            st.warning(f"⚠️ Critères à améliorer: {', '.join(criteres_faibles)}")
        else:
            st.success("[OK] Tous les critères sont au-dessus de 80%")

        st.markdown("""
        **Conseils pour améliorer la qualité:**
        - **Complétude** : Traiter les valeurs manquantes (imputation ou suppression)
        - **Unicité** : Vérifier et supprimer les doublons
        - **Validité** : Valider les plages de valeurs et les formats
        - **Cohérence** : Vérifier les relations entre les colonnes
        """)

st.divider()

# === SECTION 3 : ANALYSE CLIENTS ===
st.header("  Analyse Clients")

clients_data = appeler_api("/kpi/clients", params={'limite': 10})

col_client1, col_client2 = st.columns([2, 1])

with col_client1:
    st.subheader(" Top 10 Clients")
    df_top_clients = pd.DataFrame(clients_data['top_clients'])
    
    fig_clients = px.bar(
        df_top_clients,
        x='ca_total',
        y='nom',
        orientation='h',
        title="Top Clients par CA",
        labels={'ca_total': 'CA Total (€)', 'nom': 'Client'},
        color='nb_commandes',
        color_continuous_scale='Viridis',
        height=400
    )
    st.plotly_chart(fig_clients, use_container_width=True)

with col_client2:
    st.subheader("  Statistiques clients")
    rec = clients_data['recurrence']
    
    st.metric("Total clients", formater_nombre(rec['total_clients']))
    st.metric("Clients récurrents", formater_nombre(rec['clients_recurrents']))
    st.metric("Clients 1 achat", formater_nombre(rec['clients_1_achat']))
    st.metric("Commandes/client", f"{rec['nb_commandes_moyen']:.2f}")
    
    # Calcul du taux de fidélisation
    taux_fidelisation = (rec['clients_recurrents'] / rec['total_clients'] * 100) if rec['total_clients'] > 0 else 0
    st.metric("Taux de fidélisation", f"{taux_fidelisation:.1f}%")

# Analyse par segment
st.subheader("💼 Performance par Segment Client")
df_segments = pd.DataFrame(clients_data['segments'])

fig_segments = go.Figure()
fig_segments.add_trace(go.Bar(
    name='CA',
    x=df_segments['segment'],
    y=df_segments['ca'],
    marker_color='#3498db'
))
fig_segments.add_trace(go.Bar(
    name='Profit',
    x=df_segments['segment'],
    y=df_segments['profit'],
    marker_color='#2ecc71'
))
fig_segments.update_layout(
    title="CA et Profit par Segment",
    barmode='group',
    height=350
)
st.plotly_chart(fig_segments, use_container_width=True)

# === FOOTER ===
st.divider()
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #7f8c8d;'>
        <p>  <b>Superstore BI Dashboard</b> | Propulsé par FastAPI + Streamlit + Plotly</p>
        <p>💡 Dashboard pédagogique pour l'apprentissage de la Business Intelligence</p>
    </div>
    """,
    unsafe_allow_html=True
)
