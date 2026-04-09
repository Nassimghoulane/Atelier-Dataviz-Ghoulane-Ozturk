"""
Rapport financier PDG vs Manager
Analyse comparative des données financières par role
"""

import requests
import json
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib import colors
from datetime import datetime

# Configuration
API_URL = "http://localhost:8000"
OUTPUT_FILE = "data_quality/rapport_financier_role.pdf"

def get_kpi_data(role=None):
    """Recupere les donnees KPI pour un role specifique"""
    params = {}
    if role:
        params['role'] = role

    try:
        response = requests.get(f"{API_URL}/kpi/globaux", params=params, timeout=10)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"Erreur lors du chargement des donnees : {e}")

    return None

def format_euro(value):
    """Formate une valeur en euros"""
    return f"{value:,.2f} €".replace(",", " ")

def format_nombre(value):
    """Formate un nombre"""
    return f"{value:,}".replace(",", " ")

def create_pdf_report():
    """Cree le rapport PDF"""

    # Charger les donnees
    print("Chargement des donnees...")
    data_tous = get_kpi_data()
    data_pdg = get_kpi_data("PDG")
    data_manager = get_kpi_data("Manager")

    if not all([data_tous, data_pdg, data_manager]):
        print("Erreur : Impossible de charger les donnees")
        return

    # Creer le PDF
    print(f"Generation du PDF : {OUTPUT_FILE}")
    doc = SimpleDocTemplate(OUTPUT_FILE, pagesize=A4)
    story = []
    styles = getSampleStyleSheet()

    # Style personnalise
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
    story.append(Paragraph("Dataset : Sample Superstore (9,994 commandes)", styles['Normal']))
    story.append(Spacer(1, 0.3*inch))

    # === SECTION 1 : DONNEES GLOBALES ===
    story.append(Paragraph("1. DONNEES GLOBALES (TOUS LES ROLES)", heading_style))

    data_globale = [
        ['Metrique', 'Valeur'],
        ['Chiffre d\'affaires total', format_euro(data_tous['ca_total'])],
        ['Profit total', format_euro(data_tous['profit_total'])],
        ['Marge moyenne', f"{data_tous['marge_moyenne']:.2f}%"],
        ['Nombre de commandes', format_nombre(data_tous['nb_commandes'])],
        ['Nombre de clients', format_nombre(data_tous['nb_clients'])],
        ['Panier moyen', format_euro(data_tous['panier_moyen'])],
        ['Quantite vendue', format_nombre(data_tous['quantite_vendue'])],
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
        ['Chiffre d\'affaires', format_euro(data_pdg['ca_total']), format_euro(data_manager['ca_total']),
         f"{((data_manager['ca_total'] - data_pdg['ca_total']) / data_pdg['ca_total'] * 100):.1f}%"],
        ['Profit', format_euro(data_pdg['profit_total']), format_euro(data_manager['profit_total']),
         f"{((data_manager['profit_total'] - data_pdg['profit_total']) / data_pdg['profit_total'] * 100):.1f}%"],
        ['Marge', f"{data_pdg['marge_moyenne']:.2f}%", f"{data_manager['marge_moyenne']:.2f}%",
         f"{(data_manager['marge_moyenne'] - data_pdg['marge_moyenne']):.2f}pp"],
        ['Commandes', format_nombre(data_pdg['nb_commandes']), format_nombre(data_manager['nb_commandes']),
         f"{((data_manager['nb_commandes'] - data_pdg['nb_commandes']) / data_pdg['nb_commandes'] * 100):.1f}%"],
        ['Clients', format_nombre(data_pdg['nb_clients']), format_nombre(data_manager['nb_clients']),
         f"{((data_manager['nb_clients'] - data_pdg['nb_clients']) / data_pdg['nb_clients'] * 100):.1f}%"],
        ['Panier moyen', format_euro(data_pdg['panier_moyen']), format_euro(data_manager['panier_moyen']),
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

    # Calculs
    ca_pdg = data_pdg['ca_total']
    ca_manager = data_manager['ca_total']
    profit_pdg = data_pdg['profit_total']
    profit_manager = data_manager['profit_total']

    analysis_text = f"""
    <b>CA TOTAL (Tous) :</b> {format_euro(data_tous['ca_total'])} <br/>
    <b>CA PDG :</b> {format_euro(ca_pdg)} ({(ca_pdg / data_tous['ca_total'] * 100):.1f}% du total)<br/>
    <b>CA MANAGER :</b> {format_euro(ca_manager)} ({(ca_manager / data_tous['ca_total'] * 100):.1f}% du total)<br/>
    <br/>
    <b>PROFIT TOTAL (Tous) :</b> {format_euro(data_tous['profit_total'])} <br/>
    <b>PROFIT PDG :</b> {format_euro(profit_pdg)} ({(profit_pdg / data_tous['profit_total'] * 100):.1f}% du total)<br/>
    <b>PROFIT MANAGER :</b> {format_euro(profit_manager)} ({(profit_manager / data_tous['profit_total'] * 100):.1f}% du total)<br/>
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

    # Generer le PDF
    doc.build(story)
    print(f"[OK] PDF genere : {OUTPUT_FILE}")

if __name__ == "__main__":
    create_pdf_report()
