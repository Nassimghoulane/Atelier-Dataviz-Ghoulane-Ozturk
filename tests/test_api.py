import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
from main import app

from fastapi.testclient import TestClient
client = TestClient(app)


class TestRootEndpoint:
    def test_root_status(self):
        response = client.get("/")
        assert response.status_code == 200

    def test_root_structure(self):
        response = client.get("/")
        data = response.json()

        assert "message" in data
        assert "version" in data
        assert "dataset" in data
        assert "nb_lignes" in data
        assert "endpoints" in data
        assert data["nb_lignes"] > 0


class TestKPIGlobaux:
    def test_kpi_globaux_status(self):
        response = client.get("/kpi/globaux")
        assert response.status_code == 200

    def test_kpi_globaux_structure(self):
        response = client.get("/kpi/globaux")
        data = response.json()

        # Vérifier les champs obligatoires
        assert "ca_total" in data
        assert "nb_commandes" in data
        assert "nb_clients" in data
        assert "panier_moyen" in data
        assert "quantite_vendue" in data
        assert "profit_total" in data
        assert "marge_moyenne" in data

    def test_kpi_globaux_valeurs_positives(self):
        response = client.get("/kpi/globaux")
        data = response.json()

        assert data["ca_total"] > 0, "Le CA total doit être positif"
        assert data["nb_commandes"] > 0, "Le nombre de commandes doit être positif"
        assert data["nb_clients"] > 0, "Le nombre de clients doit être positif"
        assert data["quantite_vendue"] > 0, "La quantité vendue doit être positive"
        assert data["marge_moyenne"] >= 0, "La marge ne peut pas être négative"

    def test_kpi_globaux_avec_filtres(self):
        response = client.get("/kpi/globaux?categorie=Technology")
        assert response.status_code == 200
        data = response.json()
        assert data["ca_total"] > 0


class TestTopProduits:
    def test_top_produits_status(self):
        response = client.get("/kpi/produits/top")
        assert response.status_code == 200

    def test_top_produits_limite(self):
        response = client.get("/kpi/produits/top?limite=5")
        data = response.json()
        assert len(data) <= 5

    def test_top_produits_tri_ca(self):
        response = client.get("/kpi/produits/top?limite=10&tri_par=ca")
        data = response.json()

        # Vérifier que c'est trié en ordre décroissant
        for i in range(len(data) - 1):
            assert data[i]["ca"] >= data[i+1]["ca"]

    def test_top_produits_tri_profit(self):
        response = client.get("/kpi/produits/top?limite=10&tri_par=profit")
        data = response.json()

        # Vérifier que c'est trié en ordre décroissant
        for i in range(len(data) - 1):
            assert data[i]["profit"] >= data[i+1]["profit"]

    def test_top_produits_structure(self):
        response = client.get("/kpi/produits/top?limite=1")
        data = response.json()

        assert len(data) > 0
        produit = data[0]
        assert "produit" in produit
        assert "categorie" in produit
        assert "ca" in produit
        assert "quantite" in produit
        assert "profit" in produit


class TestCategories:
    def test_categories_status(self):
        response = client.get("/kpi/categories")
        assert response.status_code == 200

    def test_categories_non_vide(self):
        response = client.get("/kpi/categories")
        data = response.json()
        assert len(data) > 0

    def test_categories_structure(self):
        response = client.get("/kpi/categories")
        data = response.json()

        for cat in data:
            assert "categorie" in cat
            assert "ca" in cat
            assert "profit" in cat
            assert "marge_pct" in cat


class TestTemporel:
    def test_temporel_status(self):
        response = client.get("/kpi/temporel")
        assert response.status_code == 200

    def test_temporel_par_mois(self):
        response = client.get("/kpi/temporel?periode=mois")
        data = response.json()

        # Vérifier que c'est trié chronologiquement
        for i in range(len(data) - 1):
            assert data[i]["periode"] <= data[i+1]["periode"]

    def test_temporel_par_annee(self):
        response = client.get("/kpi/temporel?periode=annee")
        data = response.json()
        assert len(data) > 0

    def test_temporel_structure(self):
        response = client.get("/kpi/temporel")
        data = response.json()

        for periode in data:
            assert "periode" in periode
            assert "ca" in periode
            assert "profit" in periode
            assert "nb_commandes" in periode


class TestGeographique:
    def test_geo_status(self):
        response = client.get("/kpi/geographique")
        assert response.status_code == 200

    def test_geo_regions(self):
        response = client.get("/kpi/geographique")
        data = response.json()

        # Le dataset Superstore a 4 régions
        assert len(data) == 4

    def test_geo_structure(self):
        response = client.get("/kpi/geographique")
        data = response.json()

        for region in data:
            assert "region" in region
            assert "ca" in region
            assert "profit" in region
            assert "nb_clients" in region
            assert "nb_commandes" in region


class TestClients:
    def test_clients_status(self):
        response = client.get("/kpi/clients")
        assert response.status_code == 200

    def test_clients_structure(self):
        response = client.get("/kpi/clients")
        data = response.json()

        assert "top_clients" in data
        assert "recurrence" in data
        assert "segments" in data

    def test_clients_limite(self):
        response = client.get("/kpi/clients?limite=5")
        data = response.json()
        assert len(data["top_clients"]) <= 5

    def test_recurrence_structure(self):
        response = client.get("/kpi/clients")
        data = response.json()
        rec = data["recurrence"]

        assert "total_clients" in rec
        assert "clients_recurrents" in rec
        assert "clients_1_achat" in rec
        assert "nb_commandes_moyen" in rec


class TestFiltres:
    def test_filtres_status(self):
        response = client.get("/filters/valeurs")
        assert response.status_code == 200

    def test_filtres_structure(self):
        response = client.get("/filters/valeurs")
        data = response.json()

        assert "categories" in data
        assert "regions" in data
        assert "segments" in data
        assert "plage_dates" in data
        assert len(data["categories"]) > 0
        assert len(data["regions"]) > 0


class TestCommandes:
    def test_commandes_status(self):
        response = client.get("/data/commandes")
        assert response.status_code == 200

    def test_commandes_pagination(self):
        response = client.get("/data/commandes?limite=10")
        data = response.json()

        assert "data" in data
        assert "total" in data
        assert len(data["data"]) <= 10


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
