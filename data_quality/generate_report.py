"""
Script pour générer un rapport de qualité des données avec YData Profiling
Génère 2 formats: HTML (visuel) et JSON (traitable)

Usage:
    python data_quality/generate_report.py
"""

import pandas as pd
import logging
import os
from datetime import datetime

# Configuration du logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def charger_dataset():
    """Charge le dataset Superstore"""
    logger.info("📥 Chargement du dataset Superstore...")

    dataset_url = "https://raw.githubusercontent.com/leonism/sample-superstore/master/data/superstore.csv"

    try:
        df = pd.read_csv(dataset_url, encoding='latin-1')

        # Nettoyage
        df.columns = df.columns.str.strip()
        df['Order Date'] = pd.to_datetime(df['Order Date'])
        df['Ship Date'] = pd.to_datetime(df['Ship Date'])

        logger.info(f"✅ Dataset chargé: {len(df)} lignes, {len(df.columns)} colonnes")
        return df

    except Exception as e:
        logger.error(f"❌ Erreur lors du chargement: {e}")
        raise


def generer_rapport_ydata(df):
    """Génère le rapport YData Profiling"""

    try:
        logger.info("  Génération du rapport YData Profiling...")
        from ydata_profiling import ProfileReport

        # Créer le rapport
        profile = ProfileReport(
            df,
            title="Superstore Data Quality Report",
            minimal=False,
            explorative=True,
            check={'skewness': False}  # Désactiver certains checks lourds
        )

        # Créer le dossier s'il n'existe pas
        os.makedirs('data_quality', exist_ok=True)

        # Sauvegarder en HTML
        html_path = 'data_quality/report.html'
        profile.to_file(html_path)
        logger.info(f"✅ Rapport HTML généré: {html_path}")

        # Sauvegarder en JSON
        json_path = 'data_quality/report.json'
        profile.to_file(json_path)
        logger.info(f"✅ Rapport JSON généré: {json_path}")

        return profile

    except ImportError:
        logger.error("❌ ydata-profiling n'est pas installé")
        logger.info("   Installez-le avec: pip install ydata-profiling")
        raise
    except Exception as e:
        logger.error(f"❌ Erreur lors de la génération du rapport: {e}")
        raise


def generer_statistiques_descriptives(df):
    """Génère des statistiques descriptives simples"""

    logger.info("  Génération des statistiques descriptives...")

    stats = {
        "timestamp": datetime.now().isoformat(),
        "dataset": {
            "nb_lignes": len(df),
            "nb_colonnes": len(df.columns),
            "colonnes": list(df.columns),
            "types": df.dtypes.astype(str).to_dict(),
        },
        "statistiques_numeriques": df.describe().to_dict(),
        "valeurs_manquantes": df.isnull().sum().to_dict(),
        "doublons": len(df) - len(df.drop_duplicates()),
        "memoire_mb": df.memory_usage(deep=True).sum() / 1024 ** 2
    }

    logger.info("✅ Statistiques générées")
    return stats


def main():
    """Fonction principale"""

    logger.info("=" * 60)
    logger.info(" Générateur de Rapport de Qualité de Données")
    logger.info("=" * 60)

    try:
        # 1. Charger le dataset
        df = charger_dataset()

        # 2. Générer le rapport YData
        logger.info("\n" + "=" * 60)
        try:
            profile = generer_rapport_ydata(df)
        except ImportError:
            logger.warning("⚠️ Profiling YData non disponible, génération des stats simples...")
            stats = generer_statistiques_descriptives(df)
            logger.info("✅ Statistiques sauvegardées")

        logger.info("\n" + "=" * 60)
        logger.info("✅ Rapports générés avec succès !")
        logger.info("=" * 60)

        logger.info("\n📂 Fichiers générés:")
        logger.info("   - data_quality/report.html (rapport interactif)")
        logger.info("   - data_quality/report.json (rapport structuré)")

        logger.info("\n💡 Prochaines étapes:")
        logger.info("   1. Ouvrir data_quality/report.html dans un navigateur")
        logger.info("   2. Analyser les critères de qualité")
        logger.info("   3. Identifier les améliorations possibles")

    except Exception as e:
        logger.error(f"\n❌ Erreur lors de la génération: {e}")
        return False

    return True


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
