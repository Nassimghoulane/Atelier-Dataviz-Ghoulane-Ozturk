#   Superstore BI - API FastAPI + Dashboard Streamlit

Système complet d'analyse **Business Intelligence** du dataset **Sample Superstore** avec API REST et dashboard interactif.

## 📊 À propos du projet

Ce projet propose une solution BI complète pour analyser les données de vente d'une superstore (2014-2017):
- **Backend**: API FastAPI qui expose les KPI e-commerce (chiffre d'affaires, profit, clients, etc.)
- **Frontend**: Dashboard Streamlit avec graphiques interactifs (Plotly)
- **Architecture**: Containerisée avec Docker pour un déploiement simple

Le tout peut **s'exécuter avec une seule commande**: `docker compose up --build` ✨

##   Objectifs pédagogiques

Ce projet permet d'apprendre :
- ✅ Développement d'une **API REST** avec FastAPI
- ✅ Création de **dashboards interactifs** avec Streamlit/Plotly
- ✅ Analyse de données avec **Pandas**
- ✅ Calcul de **KPI e-commerce**
- ✅ Tests unitaires avec **pytest**

---

##   KPI implémentés

### 🔹 KPI Globaux
-   Chiffre d'affaires total
-   Nombre de commandes
- 👤 Nombre de clients uniques
-   Panier moyen
-   Quantité vendue
-   Profit total
-   Marge moyenne

### 🔹 KPI Produits
-  Top 10 produits par CA/Profit/Quantité
-   CA par catégorie
- 💹 Marge par produit
- ⚠️ Produits les moins rentables

### 🔹 KPI Clients
- 💎 Top clients par CA
- 🔄 Clients récurrents vs nouveaux
-   Fréquence d'achat
- 💼 Performance par segment

### 🔹 KPI Temporels
-   Évolution du CA par jour/mois/année
-   Comparaison des périodes
- 🌡️ Saisonnalité

### 🔹 KPI Géographiques
-   CA par région
- 📍 Nombre de clients par zone

---

## 📁 Structure du projet

```
superstore-bi/
│
├── backend/
│   └── main.py              # API FastAPI (endpoints KPI)
│
├── frontend/
│   └── dashboard.py         # Dashboard Streamlit
│
├── tests/
│   └── test_api.py          # Tests unitaires
│
├── requirements.txt         # Dépendances Python
└── README.md                # Ce fichier
```

---

## 🚀 Lancement du projet

### ⚡ Option 1: Avec Docker (Recommandé) - 1 seule commande!

#### Prérequis
- [Docker Desktop](https://www.docker.com/products/docker-desktop) installé et lancé

#### Lancer tout en une commande:
```bash
docker compose up --build
```

C'est tout! 🎉 Docker va:
1. Construire les images du backend et frontend
2. Télécharger le dataset
3. Lancer les deux services automatiquement

Puis ouvre ton navigateur:
- 📊 **Dashboard Streamlit**: http://localhost:8501
- 🔌 **API FastAPI**: http://localhost:8000
- 📚 **Documentation API**: http://localhost:8000/docs

#### Arrêter les services:
```bash
docker compose down
```

---

### 📦 Option 2: Installation locale (sans Docker)

#### Prérequis
- Python 3.8+ installé
- pip installé

#### Étapes

```bash
# 1. Installer les dépendances
pip install -r requirements.txt

# 2. Démarrer l'API (dans un terminal)
python backend/main.py
```

L'API sera accessible sur **http://localhost:8000**
📚 Documentation Swagger : **http://localhost:8000/docs**

```bash
# 3. Démarrer le Dashboard (dans un autre terminal)
streamlit run frontend/dashboard.py
```

Le dashboard sera accessible sur **http://localhost:8501**



---

## 📖 Utilisation de l'API

### Exemples de requêtes

#### **1. KPI globaux**
```bash
# Sans filtre
curl http://localhost:8000/kpi/globaux

# Avec filtres
curl "http://localhost:8000/kpi/globaux?date_debut=2015-01-01&categorie=Technology"
```

**Réponse** :
```json
{
  "ca_total": 2297200.86,
  "nb_commandes": 5009,
  "nb_clients": 793,
  "panier_moyen": 458.58,
  "quantite_vendue": 37873,
  "profit_total": 286397.02,
  "marge_moyenne": 12.47
}
```

#### **2. Top produits**
```bash
# Top 10 par CA
curl http://localhost:8000/kpi/produits/top

# Top 5 par profit
curl "http://localhost:8000/kpi/produits/top?limite=5&tri_par=profit"
```

#### **3. Performance catégories**
```bash
curl http://localhost:8000/kpi/categories
```

#### **4. Évolution temporelle**
```bash
# Par mois
curl "http://localhost:8000/kpi/temporel?periode=mois"

# Par année
curl "http://localhost:8000/kpi/temporel?periode=annee"
```

#### **5. Performance géographique**
```bash
curl http://localhost:8000/kpi/geographique
```

#### **6. Analyse clients**
```bash
curl "http://localhost:8000/kpi/clients?limite=10"
```

---

## 🎨 Fonctionnalités du Dashboard

### ✅ Filtres interactifs
-   Plage de dates
-   Catégorie
-   Région
-   Segment client

### ✅ Visualisations Plotly
-   Graphiques en barres interactifs
-   Courbes d'évolution temporelle
- 🥧 Graphiques circulaires
- 📉 Graphiques combinés

### ✅ KPI Cards
- Affichage en temps réel
- Mise en forme automatique (€, %, nombres)
- Organisation claire

### ✅ Tabs organisés
-  Produits
-   Catégories
-   Temporel
-   Géographique

---

## 🗃️ Dataset utilisé

**Source** : [Sample Superstore sur GitHub](https://github.com/leonism/sample-superstore)

**Colonnes principales** :
- `Order ID` : Identifiant de commande
- `Order Date` : Date de commande
- `Customer ID` : Identifiant client
- `Product Name` : Nom du produit
- `Category` / `Sub-Category` : Catégorie
- `Sales` : Chiffre d'affaires
- `Quantity` : Quantité
- `Discount` : Remise
- `Profit` : Profit
- `Region` : Région géographique

**Période** : 2014-2017
**Taille** : ~10 000 lignes


---

## 🔧 Personnalisation

### Ajouter un nouveau KPI

**1. Dans l'API (`backend/main.py`)** :
```python
@app.get("/kpi/mon_nouveau_kpi", tags=["KPI"])
def get_mon_nouveau_kpi():
    # Votre calcul ici
    resultat = df.groupby('colonne').sum()
    return resultat.to_dict('records')
```

**2. Dans le dashboard (`frontend/dashboard.py`)** :
```python
# Appeler l'API
data = appeler_api("/kpi/mon_nouveau_kpi")

# Créer la visualisation
fig = px.bar(data, x='colonne', y='valeur')
st.plotly_chart(fig)
```

---

## 🐛 Résolution de problèmes

### ❌ Docker: "Docker daemon is not running"
➡️ Lancez **Docker Desktop** et attendez qu'il soit prêt (icône stable en bas à droite)

### ❌ Docker: Containers ne démarrent pas
```bash
# Nettoyer et relancer
docker compose down
docker system prune
docker compose up --build
```

### ❌ Docker: "Address already in use"
➡️ Les ports 8000 ou 8501 sont déjà utilisés. Arrêtez les autres services ou changez les ports dans `docker-compose.yml`

### ❌ Erreur "Connection refused" (installation locale)
➡️ Vérifiez que l'API est démarrée : `python backend/main.py`

### ❌ Erreur "Module not found" (installation locale)
➡️ Installez les dépendances : `pip install -r requirements.txt`

### ❌ Dashboard vide (installation locale)
➡️ Vérifiez l'URL de l'API dans `dashboard.py` (ligne 41)

### ❌ Erreur de chargement du dataset
➡️ Vérifiez votre connexion internet (le CSV est téléchargé depuis GitHub)

---

## 📚 Documentation complète

### **FastAPI**
- [Documentation officielle](https://fastapi.tiangolo.com/)
- [Tutoriels](https://fastapi.tiangolo.com/tutorial/)

### **Streamlit**
- [Documentation officielle](https://docs.streamlit.io/)
- [Galerie d'exemples](https://streamlit.io/gallery)

### **Plotly**
- [Documentation Python](https://plotly.com/python/)
- [Galerie de graphiques](https://plotly.com/python/basic-charts/)

### **Pandas**
- [Documentation officielle](https://pandas.pydata.org/docs/)
- [10 minutes to pandas](https://pandas.pydata.org/docs/user_guide/10min.html)

---

TEST UNITAIRE:

curl pour verif test : curl http://localhost:8000/data/quality


lancer les test uni: 
cd C:\Users\NSM\Documents\epsi\Atelier-Report-Dataviz
  pytest tests/test_api.py -v
