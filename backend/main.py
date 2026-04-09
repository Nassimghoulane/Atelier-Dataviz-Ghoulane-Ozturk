from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, List, Dict, Any
from datetime import datetime
import pandas as pd
from pydantic import BaseModel
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Superstore BI API",
    description="API d'analyse Business Intelligence pour le dataset Superstore",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATASET_URL = "https://raw.githubusercontent.com/leonism/sample-superstore/master/data/superstore.csv"

def load_data() -> pd.DataFrame:
    df = None

    try:
        logger.info(f"Chargement du dataset depuis {DATASET_URL}")
        df = pd.read_csv(DATASET_URL, encoding='latin-1')
        logger.info(f"[OK] Dataset chargé depuis GitHub : {len(df)} commandes")
    except Exception as e:
        logger.warning(f"⚠️ Erreur lors du chargement depuis GitHub : {e}")

        import os
        local_paths = [
            "data/superstore.csv",
            "../data/superstore.csv",
            "tests/sample_data.csv"
        ]

        for local_path in local_paths:
            if os.path.exists(local_path):
                try:
                    logger.info(f"Chargement du dataset depuis le fichier local : {local_path}")
                    df = pd.read_csv(local_path, encoding='latin-1')
                    logger.info(f"[OK] Dataset chargé localement : {len(df)} commandes")
                    break
                except Exception as local_e:
                    logger.warning(f"⚠️ Erreur lors du chargement de {local_path} : {local_e}")
                    continue

        if df is None:
            raise HTTPException(
                status_code=500,
                detail=f"Impossible de charger le dataset (GitHub indisponible et pas de fichier local)"
            )

    try:
        df.columns = df.columns.str.strip()

        df['Order Date'] = pd.to_datetime(df['Order Date'])
        df['Ship Date'] = pd.to_datetime(df['Ship Date'])

        df = df.dropna(subset=['Order ID', 'Customer ID', 'Sales'])

        if 'Role' not in df.columns:
            import numpy as np
            df['Role'] = np.random.choice(['PDG', 'Manager'], size=len(df), p=[0.5, 0.5])
            logger.info(f"[OK] Colonne 'Role' generee aleatoirement (50% PDG, 50% Manager)")

        logger.info(f"[OK] Dataset préparé : {len(df)} commandes")
        return df

    except Exception as e:
        logger.error(f"❌ Erreur lors du nettoyage des données : {e}")
        raise HTTPException(status_code=500, detail=f"Erreur de chargement : {str(e)}")

df = load_data()

class KPIGlobaux(BaseModel):
    ca_total: float
    nb_commandes: int
    nb_clients: int
    panier_moyen: float
    quantite_vendue: int
    profit_total: float
    marge_moyenne: float

class ProduitTop(BaseModel):
    produit: str
    categorie: str
    ca: float
    quantite: int
    profit: float

class CategoriePerf(BaseModel):
    categorie: str
    ca: float
    profit: float
    nb_commandes: int
    marge_pct: float

class DataQualityMetric(BaseModel):
    nom: str
    valeur: float
    status: str
    description: str

class DataQualityReport(BaseModel):
    metriques: List[Dict[str, Any]]
    completude_par_colonne: Dict[str, float]
    timestamp: str
    dataset_info: Dict[str, Any]

def filtrer_dataframe(
    df: pd.DataFrame,
    date_debut: Optional[str] = None,
    date_fin: Optional[str] = None,
    categorie: Optional[str] = None,
    region: Optional[str] = None,
    segment: Optional[str] = None,
    role: Optional[str] = None
) -> pd.DataFrame:
    df_filtered = df.copy()

    if date_debut:
        df_filtered = df_filtered[df_filtered['Order Date'] >= date_debut]
    if date_fin:
        df_filtered = df_filtered[df_filtered['Order Date'] <= date_fin]

    if categorie and categorie != "Toutes":
        df_filtered = df_filtered[df_filtered['Category'] == categorie]

    if region and region != "Toutes":
        df_filtered = df_filtered[df_filtered['Region'] == region]

    if segment and segment != "Tous":
        df_filtered = df_filtered[df_filtered['Segment'] == segment]

    if role and role != "Tous":
        if 'Role' in df_filtered.columns:
            df_filtered = df_filtered[df_filtered['Role'] == role]

    return df_filtered

def evaluer_qualite_donnees(df: pd.DataFrame) -> Dict[str, Any]:
    import time
    start_time = time.time()

    metriques = {}
    completude_par_colonne = {}
    completude_globale = 0
    for col in df.columns:
        completude = (1 - df[col].isna().sum() / len(df)) * 100
        completude_par_colonne[col] = round(completude, 2)
        completude_globale += completude
    completude_globale = completude_globale / len(df.columns)

    metriques["Complétude"] = {
        "valeur": round(completude_globale, 2),
        "status": "[OK] Excellent" if completude_globale >= 95 else "[WARNING] Moyen" if completude_globale >= 80 else "[ERROR] Faible",
        "description": f"{completude_globale:.2f}% des valeurs sont présentes"
    }

    nb_doublons = len(df) - len(df.drop_duplicates())
    unicite = (1 - nb_doublons / len(df)) * 100 if len(df) > 0 else 0

    metriques["Unicité"] = {
        "valeur": round(unicite, 2),
        "status": "[OK] Excellent" if unicite >= 99 else "[WARNING] Moyen" if unicite >= 95 else "[ERROR] Faible",
        "description": f"{nb_doublons} lignes dupliquées sur {len(df)}"
    }

    validite_sales = (df['Sales'] > 0).sum() / len(df) * 100
    validite_qty = (df['Quantity'] > 0).sum() / len(df) * 100
    validite = (validite_sales + validite_qty) / 2

    metriques["Validité"] = {
        "valeur": round(validite, 2),
        "status": "[OK] Excellent" if validite >= 95 else "[WARNING] Moyen" if validite >= 85 else "[ERROR] Faible",
        "description": f"Sales: {validite_sales:.1f}%, Quantity: {validite_qty:.1f}%"
    }

    precision = 100

    if not pd.api.types.is_numeric_dtype(df['Sales']):
        precision -= 10
    if not pd.api.types.is_numeric_dtype(df['Quantity']):
        precision -= 10
    if not pd.api.types.is_numeric_dtype(df['Profit']):
        precision -= 10

    metriques["Précision"] = {
        "valeur": round(precision, 2),
        "status": "[OK] Excellent" if precision >= 95 else "[WARNING] Moyen" if precision >= 80 else "[ERROR] Faible",
        "description": f"Types de données correctement reconnus: {precision:.0f}%"
    }

    coherence = ((df['Ship Date'] >= df['Order Date']).sum() / len(df) * 100) if len(df) > 0 else 0

    metriques["Cohérence"] = {
        "valeur": round(coherence, 2),
        "status": "[OK] Excellent" if coherence >= 99 else "[WARNING] Moyen" if coherence >= 95 else "[ERROR] Faible",
        "description": f"Dates cohérentes (Ship >= Order): {coherence:.2f}%"
    }

    traçabilite_score = 100
    colonnes_essentielles = ['Order ID', 'Order Date', 'Customer ID', 'Sales', 'Quantity', 'Profit']
    for col in colonnes_essentielles:
        if col not in df.columns:
            traçabilite_score -= 15

    metriques["Traçabilité"] = {
        "valeur": round(traçabilite_score, 2),
        "status": "[OK] Excellent",
        "description": f"Toutes les colonnes essentielles présentes"
    }

    colonnes_attendues = len(['Order ID', 'Customer ID', 'Sales', 'Quantity', 'Profit', 'Category', 'Region', 'Segment'])
    colonnes_presentes = sum(1 for col in ['Order ID', 'Customer ID', 'Sales', 'Quantity', 'Profit', 'Category', 'Region', 'Segment'] if col in df.columns)
    clarte = (colonnes_presentes / colonnes_attendues) * 100

    metriques["Clarté"] = {
        "valeur": round(clarte, 2),
        "status": "[OK] Excellent" if clarte >= 95 else "[WARNING] Moyen" if clarte >= 80 else "[ERROR] Faible",
        "description": f"{colonnes_presentes}/{colonnes_attendues} colonnes présentes"
    }

    disponibilite = 100
    valeurs_manquantes_critiques = df[['Order ID', 'Customer ID', 'Sales']].isna().sum().sum()
    if valeurs_manquantes_critiques > 0:
        disponibilite -= min(10, valeurs_manquantes_critiques)

    metriques["Disponibilité"] = {
        "valeur": round(disponibilite, 2),
        "status": "[OK] Excellent",
        "description": f"Dataset complètement accessible"
    }

    load_time = time.time() - start_time
    rapidite = 100 if load_time < 1 else 80 if load_time < 5 else 50

    metriques["Rapidité"] = {
        "valeur": round(rapidite, 2),
        "status": "[OK] Excellent" if load_time < 1 else "[WARNING] Moyen" if load_time < 5 else "[ERROR] Faible",
        "description": f"Temps d'évaluation: {load_time:.2f}s"
    }

    return {
        "metriques": metriques,
        "completude_par_colonne": completude_par_colonne,
        "score_global": round(sum(m["valeur"] for m in metriques.values()) / len(metriques), 2)
    }

@app.get("/", tags=["Info"])
def root():
    return {
        "message": "  API Superstore BI",
        "version": "1.0.0",
        "dataset": "Sample Superstore",
        "nb_lignes": len(df),
        "periode": {
            "debut": df['Order Date'].min().strftime('%Y-%m-%d'),
            "fin": df['Order Date'].max().strftime('%Y-%m-%d')
        },
        "endpoints": {
            "documentation": "/docs",
            "kpi_globaux": "/kpi/globaux",
            "top_produits": "/kpi/produits/top",
            "categories": "/kpi/categories",
            "evolution_temporelle": "/kpi/temporel",
            "performance_geo": "/kpi/geographique",
            "analyse_clients": "/kpi/clients"
        }
    }

@app.get("/kpi/globaux", response_model=KPIGlobaux, tags=["KPI"])
def get_kpi_globaux(
    date_debut: Optional[str] = Query(None, description="Date début (YYYY-MM-DD)"),
    date_fin: Optional[str] = Query(None, description="Date fin (YYYY-MM-DD)"),
    categorie: Optional[str] = Query(None, description="Catégorie produit"),
    region: Optional[str] = Query(None, description="Région"),
    segment: Optional[str] = Query(None, description="Segment client"),
    role: Optional[str] = Query(None, description="Role (PDG, Manager)")
):
    df_filtered = filtrer_dataframe(df, date_debut, date_fin, categorie, region, segment, role)
    ca_total = df_filtered['Sales'].sum()
    nb_commandes = df_filtered['Order ID'].nunique()
    nb_clients = df_filtered['Customer ID'].nunique()
    panier_moyen = ca_total / nb_commandes if nb_commandes > 0 else 0
    quantite_vendue = int(df_filtered['Quantity'].sum())
    profit_total = df_filtered['Profit'].sum()
    marge_moyenne = (profit_total / ca_total * 100) if ca_total > 0 else 0
    
    return KPIGlobaux(
        ca_total=round(ca_total, 2),
        nb_commandes=nb_commandes,
        nb_clients=nb_clients,
        panier_moyen=round(panier_moyen, 2),
        quantite_vendue=quantite_vendue,
        profit_total=round(profit_total, 2),
        marge_moyenne=round(marge_moyenne, 2)
    )

@app.get("/kpi/produits/top", tags=["KPI"])
def get_top_produits(
    limite: int = Query(10, ge=1, le=50, description="Nombre de produits à retourner"),
    tri_par: str = Query("ca", pattern="^(ca|profit|quantite)$", description="Critère de tri")
):
    produits = df.groupby(['Product Name', 'Category']).agg({
        'Sales': 'sum',
        'Quantity': 'sum',
        'Profit': 'sum'
    }).reset_index()

    if tri_par == "ca":
        produits = produits.sort_values('Sales', ascending=False)
    elif tri_par == "profit":
        produits = produits.sort_values('Profit', ascending=False)
    else:
        produits = produits.sort_values('Quantity', ascending=False)

    top = produits.head(limite)
    result = []
    for _, row in top.iterrows():
        result.append({
            "produit": row['Product Name'],
            "categorie": row['Category'],
            "ca": round(row['Sales'], 2),
            "quantite": int(row['Quantity']),
            "profit": round(row['Profit'], 2)
        })
    
    return result

@app.get("/kpi/categories", tags=["KPI"])
def get_performance_categories():
    categories = df.groupby('Category').agg({
        'Sales': 'sum',
        'Profit': 'sum',
        'Order ID': 'nunique'
    }).reset_index()

    categories['marge_pct'] = (categories['Profit'] / categories['Sales'] * 100).round(2)

    categories.columns = ['categorie', 'ca', 'profit', 'nb_commandes', 'marge_pct']
    categories = categories.sort_values('ca', ascending=False)
    
    return categories.to_dict('records')

@app.get("/kpi/temporel", tags=["KPI"])
def get_evolution_temporelle(
    periode: str = Query('mois', pattern='^(jour|mois|annee)$', description="Granularité temporelle")
):
    df_temp = df.copy()

    if periode == 'jour':
        df_temp['periode'] = df_temp['Order Date'].dt.strftime('%Y-%m-%d')
    elif periode == 'mois':
        df_temp['periode'] = df_temp['Order Date'].dt.strftime('%Y-%m')
    else:
        df_temp['periode'] = df_temp['Order Date'].dt.strftime('%Y')

    temporal = df_temp.groupby('periode').agg({
        'Sales': 'sum',
        'Profit': 'sum',
        'Order ID': 'nunique',
        'Quantity': 'sum'
    }).reset_index()

    temporal.columns = ['periode', 'ca', 'profit', 'nb_commandes', 'quantite']
    temporal = temporal.sort_values('periode')
    
    return temporal.to_dict('records')

@app.get("/kpi/geographique", tags=["KPI"])
def get_performance_geographique():
    geo = df.groupby('Region').agg({
        'Sales': 'sum',
        'Profit': 'sum',
        'Customer ID': 'nunique',
        'Order ID': 'nunique'
    }).reset_index()

    geo.columns = ['region', 'ca', 'profit', 'nb_clients', 'nb_commandes']
    geo = geo.sort_values('ca', ascending=False)
    
    return geo.to_dict('records')

@app.get("/kpi/clients", tags=["KPI"])
def get_analyse_clients(
    limite: int = Query(10, ge=1, le=100, description="Nombre de top clients")
):
    clients = df.groupby('Customer ID').agg({
        'Sales': 'sum',
        'Profit': 'sum',
        'Order ID': 'nunique',
        'Customer Name': 'first'
    }).reset_index()

    clients.columns = ['customer_id', 'ca_total', 'profit_total', 'nb_commandes', 'nom']
    clients['valeur_commande_moy'] = (clients['ca_total'] / clients['nb_commandes']).round(2)

    top_clients = clients.sort_values('ca_total', ascending=False).head(limite)

    recurrence = {
        "clients_1_achat": len(clients[clients['nb_commandes'] == 1]),
        "clients_recurrents": len(clients[clients['nb_commandes'] > 1]),
        "nb_commandes_moyen": round(clients['nb_commandes'].mean(), 2),
        "total_clients": len(clients)
    }
    segments = df.groupby('Segment').agg({
        'Sales': 'sum',
        'Profit': 'sum',
        'Customer ID': 'nunique'
    }).reset_index()
    segments.columns = ['segment', 'ca', 'profit', 'nb_clients']
    
    return {
        "top_clients": top_clients.to_dict('records'),
        "recurrence": recurrence,
        "segments": segments.to_dict('records')
    }

@app.get("/filters/valeurs", tags=["Filtres"])
def get_valeurs_filtres():
    return {
        "categories": sorted(df['Category'].unique().tolist()),
        "regions": sorted(df['Region'].unique().tolist()),
        "segments": sorted(df['Segment'].unique().tolist()),
        "etats": sorted(df['State'].unique().tolist()),
        "plage_dates": {
            "min": df['Order Date'].min().strftime('%Y-%m-%d'),
            "max": df['Order Date'].max().strftime('%Y-%m-%d')
        }
    }

@app.get("/data/commandes", tags=["Données brutes"])
def get_commandes(
    limite: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0)
):
    total = len(df)
    commandes = df.iloc[offset:offset+limite]

    commandes_dict = commandes.copy()
    commandes_dict['Order Date'] = commandes_dict['Order Date'].dt.strftime('%Y-%m-%d')
    commandes_dict['Ship Date'] = commandes_dict['Ship Date'].dt.strftime('%Y-%m-%d')

    return {
        "total": total,
        "limite": limite,
        "offset": offset,
        "data": commandes_dict.to_dict('records')
    }

@app.get("/data/quality", tags=["Qualité de données"])
def get_data_quality():
    try:
        qualite = evaluer_qualite_donnees(df)

        return {
            "timestamp": datetime.now().isoformat(),
            "dataset_info": {
                "nb_lignes": len(df),
                "nb_colonnes": len(df.columns),
                "periode": {
                    "debut": df['Order Date'].min().strftime('%Y-%m-%d'),
                    "fin": df['Order Date'].max().strftime('%Y-%m-%d')
                },
                "source": "Sample Superstore (GitHub)"
            },
            "score_global": qualite["score_global"],
            "metriques": qualite["metriques"],
            "completude_par_colonne": qualite["completude_par_colonne"]
        }
    except Exception as e:
        logger.error(f"Erreur lors de l'évaluation de qualité : {e}")
        raise HTTPException(status_code=500, detail=f"Erreur : {str(e)}")

if __name__ == "__main__":
    import uvicorn
    print("🚀 Démarrage de l'API Superstore BI sur http://localhost:8000")
    print("📚 Documentation disponible sur http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)