#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Module Reporting pour l'application Streamlit ECL
=================================================

Ce module fournit l'interface Streamlit pour le reporting final.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime
import logging
from typing import Dict, Any, Optional, List
from io import BytesIO
import base64

# Import des modules
from modules.data_manager import get_data_manager

logger = logging.getLogger(__name__)

def render_reporting_step():
    """
    Affiche l'interface de l'étape reporting.
    """
    st.header("📈 Étape 4 : Reporting final et export")
    
    # Vérification des prérequis
    if 'ecl_results' not in st.session_state:
        st.warning("⚠️ Veuillez d'abord exécuter les étapes 1, 2 et 3")
        return
    
    # Description pédagogique
    with st.expander("ℹ️ Qu'est-ce que le reporting IFRS 9 ?", expanded=False):
        st.markdown("""
        **Le reporting IFRS 9** présente les résultats du calcul ECL de manière structurée :
        
        **Éléments clés du reporting :**
        - **Synthèse exécutive** : Métriques principales et tendances
        - **Analyse par portefeuille** : Répartition par segments, produits, géographies
        - **Évolution des stages** : Migrations et impacts sur les provisions
        - **Analyse de sensibilité** : Impact des variations de paramètres
        - **Réconciliation** : Mouvements des provisions période sur période
        
        **Conformité réglementaire :**
        - Respect des exigences IFRS 9
        - Traçabilité des calculs et hypothèses
        - Documentation des méthodologies
        - Validation des contrôles qualité
        """)
    
    # Génération du rapport
    if st.button("📋 Générer le rapport complet", type="primary", use_container_width=True):
        generate_comprehensive_report()
    
    # Affichage des sections du rapport
    display_reporting_sections()

def generate_comprehensive_report():
    """
    Génère un rapport complet en harmonisant les noms des colonnes en amont.
    """
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        status_text.text("📊 Compilation et harmonisation des données...")
        progress_bar.progress(20)
        
        # Récupération de toutes les données
        etl_data = st.session_state.get('etl_dataframes', {})
        staging_data = st.session_state.get('staging_results', pd.DataFrame())
        
        # Charger et HARMONISER les données ECL
        ecl_data = st.session_state.get('ecl_results', pd.DataFrame()).copy()
        if not ecl_data.empty:
            ecl_data.rename(columns={
                'STAGE': 'STAGE_FINAL',
                'ECL_TOTAL': 'ECL_FINAL',
                'PD_BASE': 'PD_FINALE',
                'LGD_BASE': 'LGD_FINALE'
            }, inplace=True)

        status_text.text("📈 Génération des graphiques...")
        progress_bar.progress(40)
        
        # Génération des visualisations (qui fonctionneront maintenant)
        charts = generate_all_charts(etl_data, staging_data, ecl_data)
        
        status_text.text("📋 Création du rapport...")
        progress_bar.progress(60)
        
        # Génération du rapport (qui fonctionnera maintenant)
        report_data = compile_report_data(etl_data, staging_data, ecl_data, charts)
        
        status_text.text("💾 Sauvegarde du rapport...")
        progress_bar.progress(80)
        
        # Sauvegarde
        data_manager = get_data_manager()
        etl_date = st.session_state.get('etl_date', datetime.now().strftime('%Y%m%d'))
        
        # Sauvegarde du rapport de synthèse
        rapport_path = data_manager.save_dataframe(
            report_data['summary'],
            "RAPPORT_FINAL_SYNTHESE",
            etl_date
        )
        
        # Stockage en session
        st.session_state.report_data = report_data
        st.session_state.reporting_done = True
        
        progress_bar.progress(100)
        status_text.text("✅ Rapport généré avec succès !")
        
        st.success("📋 Rapport complet généré avec succès !")
        st.balloons()
        
    except Exception as e:
        st.error(f"❌ Erreur lors de la génération du rapport : {str(e)}")
        logger.error(f"Erreur reporting: {e}")

def generate_all_charts(etl_data, staging_data, ecl_data):
    """
    Génère tous les graphiques pour le rapport.
    """
    charts = {}
    
    try:
        # Graphique de distribution des stages
        if not staging_data.empty and 'STAGE_FINAL' in staging_data.columns:
            stage_dist = staging_data['STAGE_FINAL'].value_counts().sort_index()
            charts['stage_distribution'] = px.pie(
                values=stage_dist.values,
                names=[f'Stage {i}' for i in stage_dist.index],
                title="Distribution des expositions par stage"
            )
        
        # Graphique ECL par stage
        if not ecl_data.empty and 'STAGE_FINAL' in ecl_data.columns:
            ecl_by_stage = ecl_data.groupby('STAGE_FINAL')['ECL_FINAL'].sum()
            charts['ecl_by_stage'] = px.bar(
                x=[f'Stage {i}' for i in ecl_by_stage.index],
                y=ecl_by_stage.values,
                title="ECL par stage",
                labels={'x': 'Stage', 'y': 'ECL (€)'}
            )
        
        # Graphique de taux de provision
        if not ecl_data.empty and all(col in ecl_data.columns for col in ['STAGE_FINAL', 'MONTANT_RESIDUEL', 'ECL_FINAL']):
            provision_rates = ecl_data.groupby('STAGE_FINAL').apply(
                lambda x: (x['ECL_FINAL'].sum() / x['MONTANT_RESIDUEL'].sum() * 100) if x['MONTANT_RESIDUEL'].sum() > 0 else 0
            )
            charts['provision_rates'] = px.bar(
                x=[f'Stage {i}' for i in provision_rates.index],
                y=provision_rates.values,
                title="Taux de provision par stage (%)",
                labels={'x': 'Stage', 'y': 'Taux de provision (%)'}
            )
        
        # Graphique par type de produit
        if not ecl_data.empty and 'TYPE_PRODUIT' in ecl_data.columns:
            ecl_by_product = ecl_data.groupby('TYPE_PRODUIT')['ECL_FINAL'].sum()
            charts['ecl_by_product'] = px.bar(
                x=ecl_by_product.index,
                y=ecl_by_product.values,
                title="ECL par type de produit",
                labels={'x': 'Type de produit', 'y': 'ECL (€)'}
            )
        
    except Exception as e:
        logger.error(f"Erreur génération graphiques: {e}")
    
    return charts

def compile_report_data(etl_data, staging_data, ecl_data, charts):
    """
    Compile toutes les données du rapport.
    """
    report_data = {}
    
    # Métriques principales
    total_expositions = len(staging_data) if not staging_data.empty else 0
    total_montant = staging_data['MONTANT_RESIDUEL'].sum() if not staging_data.empty and 'MONTANT_RESIDUEL' in staging_data.columns else 0
    total_ecl = ecl_data['ECL_FINAL'].sum() if not ecl_data.empty and 'ECL_FINAL' in ecl_data.columns else 0
    taux_provision_global = (total_ecl / total_montant * 100) if total_montant > 0 else 0
    
    # Rapport de synthèse
    summary_data = {
        'METRIQUE': [
            'Date de reporting',
            'Nombre total d\'expositions',
            'Montant total des expositions (€)',
            'ECL total (€)',
            'Taux de provision global (%)',
            'Nombre d\'expositions Stage 1',
            'Nombre d\'expositions Stage 2',
            'Nombre d\'expositions Stage 3'
        ],
        'VALEUR': [
            st.session_state.get('etl_date', 'N/A'),
            f"{total_expositions:,}",
            f"{total_montant:,.0f}",
            f"{total_ecl:,.0f}",
            f"{taux_provision_global:.2f}",
            f"{len(staging_data[staging_data['STAGE_FINAL'] == 1]):,}" if not staging_data.empty and 'STAGE_FINAL' in staging_data.columns else "0",
            f"{len(staging_data[staging_data['STAGE_FINAL'] == 2]):,}" if not staging_data.empty and 'STAGE_FINAL' in staging_data.columns else "0",
            f"{len(staging_data[staging_data['STAGE_FINAL'] == 3]):,}" if not staging_data.empty and 'STAGE_FINAL' in staging_data.columns else "0"
        ]
    }
    
    report_data['summary'] = pd.DataFrame(summary_data)
    report_data['charts'] = charts
    report_data['metrics'] = {
        'total_expositions': total_expositions,
        'total_montant': total_montant,
        'total_ecl': total_ecl,
        'taux_provision_global': taux_provision_global
    }
    
    return report_data

def display_reporting_sections():
    """
    Affiche les sections du rapport si disponibles.
    """
    if 'report_data' not in st.session_state:
        st.info("👆 Cliquez sur 'Générer le rapport complet' pour voir les résultats.")
        return
    
    report_data = st.session_state.report_data
    
    # Onglets pour les différentes sections
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Synthèse exécutive",
        "📈 Visualisations",
        "🔍 Analyse détaillée",
        "📋 Contrôles qualité",
        "📁 Export final"
    ])
    
    with tab1:
        display_executive_summary(report_data)
    
    with tab2:
        display_visualizations(report_data)
    
    with tab3:
        display_detailed_analysis()
    
    with tab4:
        display_quality_controls()
    
    with tab5:
        display_final_export()

def display_executive_summary(report_data):
    """
    Affiche la synthèse exécutive.
    """
    st.subheader("📊 Synthèse exécutive")
    
    # Métriques principales en colonnes
    metrics = report_data['metrics']
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Expositions totales",
            f"{metrics['total_expositions']:,}",
            help="Nombre total d'expositions analysées"
        )
    
    with col2:
        st.metric(
            "Montant total",
            f"{metrics['total_montant']:,.0f} €",
            help="Montant total des expositions"
        )
    
    with col3:
        st.metric(
            "ECL total",
            f"{metrics['total_ecl']:,.0f} €",
            help="Montant total des pertes de crédit attendues"
        )
    
    with col4:
        st.metric(
            "Taux de provision",
            f"{metrics['taux_provision_global']:.2f}%",
            help="Taux de provision global (ECL/Exposition)"
        )
    
    # Tableau de synthèse détaillé
    st.write("**Métriques détaillées :**")
    st.dataframe(report_data['summary'], use_container_width=True, hide_index=True)
    
    # Points clés
    st.write("**Points clés de l'analyse :**")
    
    # Calcul automatique des insights
    insights = generate_key_insights()
    
    for insight in insights:
        st.write(f"• {insight}")

def generate_key_insights():
    """
    Génère automatiquement des insights clés.
    """
    insights = []
    
    try:
        # Récupération des données de staging
        staging_data = st.session_state.get('staging_results', pd.DataFrame())
        
        # CORRECTION 1 : Charger ET harmoniser les données ECL
        ecl_data = st.session_state.get('ecl_results', pd.DataFrame()).copy()
        if not ecl_data.empty:
            ecl_data.rename(columns={
                'STAGE': 'STAGE_FINAL',
                'ECL_TOTAL': 'ECL_FINAL'
            }, inplace=True)
        
        if not staging_data.empty and 'STAGE_FINAL' in staging_data.columns:
            stage_dist = staging_data['STAGE_FINAL'].value_counts(normalize=True) * 100
            if 1 in stage_dist.index:
                insights.append(f"Stage 1 représente {stage_dist[1]:.1f}% des expositions (portefeuille sain)")
            if 2 in stage_dist.index and stage_dist[2] > 10:
                insights.append(f"Stage 2 représente {stage_dist[2]:.1f}% des expositions (attention requise)")
            if 3 in stage_dist.index and stage_dist[3] > 5:
                insights.append(f"Stage 3 représente {stage_dist[3]:.1f}% des expositions (défauts avérés)")
        
        # CORRECTION 2 : Utiliser les noms de colonnes harmonisés
        if not ecl_data.empty and all(col in ecl_data.columns for col in ['STAGE_FINAL', 'ECL_FINAL']):
            ecl_by_stage = ecl_data.groupby('STAGE_FINAL')['ECL_FINAL'].sum()
            total_ecl = ecl_by_stage.sum()
            
            if total_ecl > 0:
                for stage in [1, 2, 3]:
                    if stage in ecl_by_stage.index:
                        pct = ecl_by_stage[stage] / total_ecl * 100
                        if pct > 50:
                            insights.append(f"Stage {stage} concentre {pct:.1f}% des ECL totaux")
        
        if not ecl_data.empty and 'MONTANT_RESIDUEL' in ecl_data.columns and 'ECL_FINAL' in ecl_data.columns:
            total_montant = ecl_data['MONTANT_RESIDUEL'].sum()
            total_ecl = ecl_data['ECL_FINAL'].sum()
            taux_global = (total_ecl / total_montant * 100) if total_montant > 0 else 0
            
            if taux_global < 1:
                insights.append(f"Portefeuille de bonne qualité avec un taux de provision de {taux_global:.2f}%")
            elif taux_global > 3:
                insights.append(f"Portefeuille nécessitant une attention particulière (taux de provision: {taux_global:.2f}%)")
    
    except Exception as e:
        logger.error(f"Erreur génération insights: {e}")
        insights.append("Analyse automatique non disponible")
    
    return insights if insights else ["Analyse en cours..."]

def display_visualizations(report_data):
    """
    Affiche les visualisations du rapport.
    """
    st.subheader("📈 Visualisations")
    
    charts = report_data.get('charts', {})
    
    if not charts:
        st.info("Aucune visualisation disponible.")
        return
    
    # Affichage des graphiques en grille
    col1, col2 = st.columns(2)
    
    chart_items = list(charts.items())
    
    for i, (chart_name, chart) in enumerate(chart_items):
        if i % 2 == 0:
            with col1:
                st.plotly_chart(chart, use_container_width=True)
        else:
            with col2:
                st.plotly_chart(chart, use_container_width=True)
    
    # Graphique de comparaison avancé
    create_advanced_comparison_chart()

def create_advanced_comparison_chart():
    """
    Crée un graphique de comparaison avancé.
    """
    st.write("**Analyse comparative avancée :**")
    
    try:
        ecl_data = st.session_state.get('ecl_results', pd.DataFrame())
        
        if not ecl_data.empty and all(col in ecl_data.columns for col in ['STAGE_FINAL', 'MONTANT_RESIDUEL', 'ECL_FINAL']):
            
            # Création d'un graphique combiné
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=(
                    'Exposition par Stage',
                    'ECL par Stage',
                    'Taux de Provision par Stage',
                    'Distribution des Montants'
                ),
                specs=[[{"type": "bar"}, {"type": "bar"}],
                       [{"type": "bar"}, {"type": "histogram"}]]
            )
            
            # Données par stage
            stage_stats = ecl_data.groupby('STAGE_FINAL').agg({
                'MONTANT_RESIDUEL': 'sum',
                'ECL_FINAL': 'sum'
            })
            stage_stats['TAUX_PROVISION'] = (stage_stats['ECL_FINAL'] / stage_stats['MONTANT_RESIDUEL'] * 100)
            
            # Graphique 1: Exposition par stage
            fig.add_trace(
                go.Bar(x=[f'Stage {i}' for i in stage_stats.index], 
                      y=stage_stats['MONTANT_RESIDUEL'], 
                      name='Exposition'),
                row=1, col=1
            )
            
            # Graphique 2: ECL par stage
            fig.add_trace(
                go.Bar(x=[f'Stage {i}' for i in stage_stats.index], 
                      y=stage_stats['ECL_FINAL'], 
                      name='ECL'),
                row=1, col=2
            )
            
            # Graphique 3: Taux de provision par stage
            fig.add_trace(
                go.Bar(x=[f'Stage {i}' for i in stage_stats.index], 
                      y=stage_stats['TAUX_PROVISION'], 
                      name='Taux Provision'),
                row=2, col=1
            )
            
            # Graphique 4: Distribution des montants
            fig.add_trace(
                go.Histogram(x=ecl_data['MONTANT_RESIDUEL'], 
                           name='Distribution Montants'),
                row=2, col=2
            )
            
            fig.update_layout(height=600, showlegend=False, title_text="Analyse comparative complète")
            st.plotly_chart(fig, use_container_width=True)
    
    except Exception as e:
        st.error(f"Erreur lors de la création du graphique comparatif : {str(e)}")

def display_detailed_analysis():
    """
    Affiche l'analyse détaillée.
    """
    st.subheader("🔍 Analyse détaillée")
    

    staging_data = st.session_state.get('staging_results', pd.DataFrame())

    # CORRECTION : Ajouter cette ligne pour définir la variable ecl_data
    ecl_data = st.session_state.get('ecl_results', pd.DataFrame())
    if staging_data.empty:
        st.info("Données d'analyse non disponibles.")
        return

    st.write("**Analyse des migrations de stages :**")
    
    if all(col in staging_data.columns for col in ['STAGE_ACTUEL', 'STAGE_FINAL']):
        # CORRECTION : Convertir les colonnes de stage en chaînes de caractères AVANT crosstab
        staging_data_str = staging_data.copy()
        staging_data_str['STAGE_ACTUEL'] = 'Stage ' + staging_data_str['STAGE_ACTUEL'].astype(str)
        staging_data_str['STAGE_FINAL'] = 'Stage ' + staging_data_str['STAGE_FINAL'].astype(str)

        migration_matrix = pd.crosstab(
            staging_data_str['STAGE_ACTUEL'], 
            staging_data_str['STAGE_FINAL'],
            margins=True,
            margins_name="Total"
        )
        
        st.dataframe(migration_matrix.reset_index(), use_container_width=True, hide_index=True)
        
        # Calcul du taux de migration
        total_migrations = len(staging_data[staging_data['STAGE_ACTUEL'] != staging_data['STAGE_FINAL']])
        taux_migration = (total_migrations / len(staging_data) * 100) if len(staging_data) > 0 else 0
        st.metric("Taux de migration", f"{taux_migration:.2f}%")
    
    # Analyse de concentration (le reste de la fonction est inchangé)
    st.write("**Analyse de concentration :**")
    
    if 'TYPE_CONTREPARTIE' in ecl_data.columns and 'MONTANT_RESIDUEL' in ecl_data.columns and 'ECL_TOTAL' in ecl_data.columns:
        concentration_cp = ecl_data.groupby('TYPE_CONTREPARTIE').agg({
            'MONTANT_RESIDUEL': 'sum',
            'ECL_TOTAL': 'sum'
        }).sort_values('MONTANT_RESIDUEL', ascending=False)
        
        concentration_cp['PART_EXPOSITION'] = (concentration_cp['MONTANT_RESIDUEL'] / concentration_cp['MONTANT_RESIDUEL'].sum() * 100).round(2)
        concentration_cp['PART_ECL'] = (concentration_cp['ECL_TOTAL'] / concentration_cp['ECL_TOTAL'].sum() * 100).round(2)
        
        st.dataframe(concentration_cp, use_container_width=True)

def display_quality_controls():
    """
    Affiche les contrôles qualité avec les bons noms de colonnes.
    """
    st.subheader("📋 Contrôles qualité")
    
    # Récupération des données
    staging_data = st.session_state.get('staging_results', pd.DataFrame())
    ecl_data = st.session_state.get('ecl_results', pd.DataFrame())
    
    controls = []
    
    # Contrôle 1: Cohérence des montants
    if not staging_data.empty and not ecl_data.empty and 'MONTANT_RESIDUEL' in staging_data.columns and 'MONTANT_RESIDUEL' in ecl_data.columns:
        montant_staging = staging_data['MONTANT_RESIDUEL'].sum()
        montant_ecl = ecl_data['MONTANT_RESIDUEL'].sum()
        diff_montant = abs(montant_staging - montant_ecl)
        controls.append({
            'Contrôle': 'Cohérence montants staging vs ECL',
            'Statut': '✅ OK' if diff_montant < 1 else '⚠️ Attention',
            'Détail': f'Différence: {diff_montant:,.2f} €'
        })
    
    # Contrôle 2: Complétude des données
    if not ecl_data.empty:
        # CORRECTION : Utiliser les vrais noms de colonnes produits par le calculateur
        colonnes_requises = ['MONTANT_RESIDUEL', 'ECL_TOTAL', 'PD_BASE', 'LGD_BASE', 'STAGE']
        colonnes_manquantes = [col for col in colonnes_requises if col not in ecl_data.columns]
        
        controls.append({
            'Contrôle': 'Complétude des colonnes ECL',
            'Statut': '✅ OK' if not colonnes_manquantes else '❌ KO',
            'Détail': f'Colonnes manquantes: {colonnes_manquantes}' if colonnes_manquantes else 'Toutes les colonnes présentes'
        })
    
    # Contrôle 3: Valeurs aberrantes
    if not ecl_data.empty and 'ECL_TOTAL' in ecl_data.columns:
        ecl_negatifs = len(ecl_data[ecl_data['ECL_TOTAL'] < 0])
        controls.append({
            'Contrôle': 'Valeurs ECL négatives',
            'Statut': '✅ OK' if ecl_negatifs == 0 else '⚠️ Attention',
            'Détail': f'{ecl_negatifs} ECL négatifs détectés'
        })
    
    # Contrôle 4: Validité des stages
    if not staging_data.empty and 'STAGE_FINAL' in staging_data.columns:
        stages_valides = staging_data['STAGE_FINAL'].isin([1, 2, 3]).all()
        controls.append({
            'Contrôle': 'Validité des stages',
            'Statut': '✅ OK' if stages_valides else '❌ KO',
            'Détail': 'Tous les stages sont valides (1, 2, 3)' if stages_valides else 'Stages invalides détectés'
        })
    
    # Affichage des contrôles
    if controls:
        controls_df = pd.DataFrame(controls)
        st.dataframe(controls_df, use_container_width=True, hide_index=True)
        
        nb_ok = len(controls_df[controls_df['Statut'].str.contains('✅')])
        nb_warning = len(controls_df[controls_df['Statut'].str.contains('⚠️')])
        nb_ko = len(controls_df[controls_df['Statut'].str.contains('❌')])
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Contrôles OK", nb_ok)
        col2.metric("Avertissements", nb_warning)
        col3.metric("Erreurs", nb_ko)
    else:
        st.info("Aucun contrôle qualité disponible.")

def display_final_export():
    """
    Affiche les options d'export final.
    """
    st.subheader("📁 Export final")
    
    # Liste des fichiers générés
    data_manager = get_data_manager()
    available_files = data_manager.list_available_files()
    
    st.write("**Fichiers générés durant le processus :**")
    
    all_files = available_files['data'] + available_files['results']
    
    if all_files:
        for filename in sorted(all_files):
            file_info = data_manager.get_file_info(filename)
            if file_info:
                col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
                
                with col1:
                    # Icône selon le type de fichier
                    if 'ETL' in filename:
                        icon = "🎛️"
                    elif 'STAGING' in filename:
                        icon = "🔄"
                    elif 'ECL' in filename:
                        icon = "📊"
                    elif 'RAPPORT' in filename:
                        icon = "📋"
                    else:
                        icon = "📄"
                    
                    st.write(f"{icon} {filename}")
                
                with col2:
                    st.write(f"{file_info['size'] / 1024:.1f} KB")
                
                with col3:
                    st.write(file_info['modified'].strftime('%H:%M'))
                
                with col4:
                    # Bouton de téléchargement
                    with open(file_info['path'], 'rb') as f:
                        st.download_button(
                            "⬇️",
                            f.read(),
                            filename,
                            mime='text/csv',
                            key=f"download_final_{filename}"
                        )
    
    else:
        st.info("Aucun fichier disponible.")
    
    # Export complet en ZIP
    st.write("**Export complet :**")
    
    if st.button("📦 Télécharger tout en ZIP"):
        create_complete_zip_export()

def create_complete_zip_export():
    """
    Crée un export ZIP complet.
    """
    try:
        import zipfile
        from io import BytesIO
        
        # Création du ZIP en mémoire
        zip_buffer = BytesIO()
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            
            # Ajout des fichiers de données
            data_manager = get_data_manager()
            available_files = data_manager.list_available_files()
            
            all_files = available_files['data'] + available_files['results']
            
            for filename in all_files:
                file_info = data_manager.get_file_info(filename)
                if file_info:
                    zip_file.write(file_info['path'], filename)
            
            # Ajout d'un README
            readme_content = generate_readme_content()
            zip_file.writestr("README.md", readme_content)
            
            # Ajout d'un rapport de synthèse
            if 'report_data' in st.session_state:
                summary_content = st.session_state.report_data['summary'].to_csv(index=False)
                zip_file.writestr("RAPPORT_SYNTHESE.csv", summary_content)
        
        zip_buffer.seek(0)
        
        # Téléchargement
        st.download_button(
            "📥 Télécharger l'archive complète",
            zip_buffer.getvalue(),
            f"ecl_ifrs9_complet_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
            mime='application/zip'
        )
        
        st.success("✅ Archive ZIP créée avec succès !")
        
    except Exception as e:
        st.error(f"❌ Erreur lors de la création de l'archive : {str(e)}")

def generate_readme_content():
    """
    Génère le contenu du README pour l'export.
    """
    etl_date = st.session_state.get('etl_date', 'N/A')
    
    readme = f"""# Rapport ECL IFRS 9

## Informations générales
- **Date de génération**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **Date de reporting**: {etl_date}
- **Application**: ECL IFRS 9 Calculator v1.0

## Structure des fichiers

### Données d'entrée (ETL)
- `contreparties_*.csv`: Données des contreparties
- `expositions_enrichies_*.csv`: Expositions avec enrichissements
- `garanties_*.csv`: Données des garanties
- `parametres_marche_*.csv`: Paramètres de marché
- `criteres_*.csv`: Critères de staging

### Résultats de staging
- `EXPOSITIONS_STAGED_*.csv`: Expositions avec stages finaux

### Résultats ECL
- `ECL_RESULTATS_DETAILLES_*.csv`: Résultats détaillés du calcul ECL
- `ECL_RAPPORT_SYNTHESE_*.csv`: Rapport de synthèse ECL

### Rapports finaux
- `RAPPORT_FINAL_SYNTHESE_*.csv`: Synthèse exécutive
- `RAPPORT_SYNTHESE.csv`: Métriques principales

## Méthodologie

### Étape 1: Simulation ETL
Génération de données synthétiques réalistes reproduisant la structure des données bancaires.

### Étape 2: Staging IFRS 9
Application des règles de staging pour classifier les expositions en 3 stages selon leur risque de crédit.

### Étape 3: Calcul ECL
Calcul des pertes de crédit attendues selon la formule: ECL = PD × LGD × EAD

### Étape 4: Reporting
Génération des rapports de synthèse et visualisations.

## Contact
Pour toute question sur cette analyse, veuillez contacter l'équipe de gestion des risques.
"""
    
    return readme

