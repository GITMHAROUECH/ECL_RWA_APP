#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Module ETL pour l'application Streamlit ECL
==========================================

Ce module fournit l'interface Streamlit pour la simulation ETL.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import logging
from typing import Dict, Any, Optional

# Import du module ETL original
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from etl_simulation import main as etl_main
from modules.data_manager import get_data_manager
from modules.file_manager import archiver_resultats

logger = logging.getLogger(__name__)

def render_etl_step():
    """
    Affiche l'interface de l'étape Simulations.
    """
    st.header("🎛️ Étape 1 : Simulation des données")
    
    # Description pédagogique
    with st.expander("ℹ️ Qu'est-ce que la simulation ETL dans ce simulateur ECL ?", expanded=False):
        st.markdown("""
            Cette étape génère automatiquement un jeu de **données synthétiques réalistes** nécessaires à la démonstration complète du processus **ECL IFRS 9**.

            Elle reproduit les étapes clés d’un processus **ETL (Extract - Transform - Load)** appliqué aux données bancaires :

            - **Extract** : création artificielle de contreparties, expositions, garanties, notations, scénarios macroéconomiques, etc.
            - **Transform** : enrichissement des données avec des indicateurs de risque (LTV, restructuration, watchlist, notation, etc.).
            - **Load** : sauvegarde des fichiers `.csv` dans le dossier `data/` pour être utilisés dans les étapes suivantes du pipeline (staging, calcul ECL, reporting).

            📁 Fichiers générés :
            - `CORE_CONTREPARTIES_*.csv` : informations sur les clients (type, segment, pays, revenus, etc.)
            - `CORE_EXPOSITIONS_*.csv` : prêts et engagements (montant, taux, impayés, etc.)
            - `CORE_GARANTIES_*.csv` : sûretés associées aux prêts
            - `MOODY_RATINGS_*.csv` : notations internes ou externes
            - `RISK_STAGING_*.csv` : règles de classification en Stage 1/2/3
            - `SAS_PARAMETRES_*.csv` : paramètres de risque PD, LGD, CCF par segment
            - `MARKET_MACRO_*.csv` : scénarios macroéconomiques (croissance, inflation, etc.)
            - `RISK_DEFAUTS_*.csv` : historique des défauts simulés
            - `ENRICHED_EXPOSITIONS_*.csv` : jeu final enrichi pour le calcul
            - `EXPOSITIONS_STAGED_*.csv` : expositions avec stage final après application des règles

            🔍 Ces fichiers servent de **base de démonstration** pour les étapes suivantes du simulateur pédagogique (Staging, Calcul ECL, Reporting), tout en garantissant la confidentialité et la reproductibilité.
            """)

    # Configuration des paramètres
    st.subheader("⚙️ Configuration de la simulation")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Date de reporting
        date_reporting = st.date_input(
            "Date de reporting",
            value=datetime.now().date(),
            help="Date de référence pour la simulation des données"
        )
        
        # Nombre de contreparties
        nb_contreparties = st.slider(
            "Nombre de contreparties",
            min_value=500,
            max_value=2000,
            value=1000,
            step=100,
            help="Nombre de contreparties à générer (clients, entreprises, etc.)"
        )
    
    with col2:
        # Nombre d'expositions
        nb_expositions = st.slider(
            "Nombre d'expositions",
            min_value=1000,
            max_value=5000,
            value=2500,
            step=250,
            help="Nombre d'expositions à générer (prêts, crédits, etc.)"
        )
        
        # Graine aléatoire
        seed = st.number_input(
            "Graine aléatoire",
            min_value=1,
            max_value=9999,
            value=42,
            help="Pour la reproductibilité des résultats"
        )
    
    # Bouton de génération
    if st.button("🚀 Générer les données", type="primary", use_container_width=True):
        generate_expositions_data(date_reporting, nb_contreparties, nb_expositions, seed)
    
    # Affichage des résultats si disponibles
    display_expositions_results()

def generate_expositions_data(date_reporting: datetime, nb_contreparties: int, nb_expositions: int, seed: int):
    """
    Génère les données ETL avec les paramètres spécifiés.
    """
      # ÉTAPE D'ARCHIVAGE 
    with st.spinner("Archivage des résultats précédents..."):
        archiver_resultats()

    # Conversion de la date
    date_str = date_reporting.strftime("%Y%m%d")
    
    # Barre de progression
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        status_text.text("🔄 Initialisation de la simulation ETL...")
        progress_bar.progress(10)
        
        # Modification temporaire des paramètres globaux
        import etl_simulation
        original_nb_contreparties = etl_simulation.NB_CONTREPARTIES
        original_nb_expositions = etl_simulation.NB_EXPOSITIONS
        original_seed = etl_simulation.SEED
        
        etl_simulation.NB_CONTREPARTIES = nb_contreparties
        etl_simulation.NB_EXPOSITIONS = nb_expositions
        etl_simulation.SEED = seed
        
        status_text.text("📊 Génération des données...")
        progress_bar.progress(30)
        
        # Exécution de l'ETL
        dataframes = etl_main(date_str)
        
        progress_bar.progress(80)
        status_text.text("💾 Sauvegarde des résultats...")
        
        # Restauration des paramètres originaux
        etl_simulation.NB_CONTREPARTIES = original_nb_contreparties
        etl_simulation.NB_EXPOSITIONS = original_nb_expositions
        etl_simulation.SEED = original_seed
        
        if dataframes:
            # Stockage en session
            st.session_state.etl_dataframes = dataframes
            st.session_state.etl_date = date_str
            st.session_state.etl_params = {
                'nb_contreparties': nb_contreparties,
                'nb_expositions': nb_expositions,
                'seed': seed
            }
            
            progress_bar.progress(100)
            status_text.text("✅ Génération terminée avec succès !")
            
            st.success(f"Données générées avec succès pour {len(dataframes)} tables !")
            st.balloons()
            
        else:
            st.error("❌ Erreur lors de la génération des données")
            
    except Exception as e:
        st.error(f"❌ Erreur lors de la génération : {str(e)}")
        logger.error(f"Erreur ETL: {e}")

def display_expositions_results():
    """
    Affiche les résultats de simulateur si disponibles.
    """
    if 'etl_dataframes' not in st.session_state:
        st.info("👆 Configurez les paramètres et cliquez sur 'Générer les données' pour commencer.")
        return
    
    dataframes = st.session_state.etl_dataframes
    etl_params = st.session_state.etl_params
    
    st.subheader("📊 Résultats de la simulation ETL")
    
    # Onglets pour les différentes vues
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Résumé", "🔍 Aperçu des données", "✅ Qualité", "📁 Export"])
    
    with tab1:
        display_summary_tab(dataframes, etl_params)
    
    with tab2:
        display_data_preview_tab(dataframes)
    
    with tab3:
        display_quality_tab(dataframes)
    
    with tab4:
        display_export_tab(dataframes)

def display_summary_tab(dataframes: Dict[str, pd.DataFrame], params: Dict[str, Any]):
    """
    Affiche l'onglet résumé.
    """
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric("Contreparties générées", f"{params['nb_contreparties']:,}")
        st.metric("Expositions générées", f"{params['nb_expositions']:,}")
        
        if 'expositions_enrichies' in dataframes:
            montant_total = dataframes['expositions_enrichies']['MONTANT_RESIDUEL'].sum()
            st.metric("Montant total", f"{montant_total:,.0f} €")
    
    with col2:
        st.metric("Tables générées", len(dataframes))
        st.metric("Graine utilisée", params['seed'])
        
        if 'garanties' in dataframes:
            nb_garanties = len(dataframes['garanties'])
            st.metric("Garanties générées", f"{nb_garanties:,}")
    
    # Graphiques de distribution
    if 'expositions_enrichies' in dataframes:
        df_exp = dataframes['expositions_enrichies']
        
        # Distribution par type de contrepartie
        type_counts = df_exp['TYPE_CONTREPARTIE'].value_counts().reset_index()
        type_counts.columns = ['TYPE_CONTREPARTIE', 'count']
        
        fig_type = px.bar(
            type_counts,
            x='TYPE_CONTREPARTIE',
            y='count',
            title="Distribution des expositions par type de contrepartie",
            labels={'TYPE_CONTREPARTIE': 'Type de contrepartie', 'count': 'Nombre d\'expositions'}
        )
        st.plotly_chart(fig_type, use_container_width=True)
        
        # Distribution par stage initial
        if 'STAGE_ACTUEL' in df_exp.columns:
            stage_counts = df_exp['STAGE_ACTUEL'].value_counts().reset_index()
            stage_counts.columns = ['STAGE_ACTUEL', 'count']
            
            fig_stage = px.pie(
                stage_counts,
                values='count',
                names='STAGE_ACTUEL',
                title="Répartition des stages initiaux"
            )
            st.plotly_chart(fig_stage, use_container_width=True)

def display_data_preview_tab(dataframes: Dict[str, pd.DataFrame]):
    """
    Affiche l'onglet aperçu des données.
    """
    st.write("Sélectionnez une table pour voir un aperçu des données :")
    
    table_names = list(dataframes.keys())
    selected_table = st.selectbox("Table", table_names)
    
    if selected_table and selected_table in dataframes:
        df = dataframes[selected_table]
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Lignes", f"{len(df):,}")
        with col2:
            st.metric("Colonnes", len(df.columns))
        with col3:
            memory_usage = df.memory_usage(deep=True).sum() / 1024 / 1024
            st.metric("Taille", f"{memory_usage:.1f} MB")
        
        # Aperçu des données
        st.write("**Aperçu des données :**")
        st.dataframe(df.head(10), use_container_width=True)
        
        # Informations sur les colonnes
        with st.expander("ℹ️ Informations sur les colonnes"):
            col_info = pd.DataFrame({
                'Colonne': df.columns,
                'Type': df.dtypes,
                'Valeurs non nulles': df.count(),
                'Valeurs nulles': df.isnull().sum(),
                '% Complétude': (df.count() / len(df) * 100).round(1)
            })
            st.dataframe(col_info, use_container_width=True)

def display_quality_tab(dataframes: Dict[str, pd.DataFrame]):
    """
    Affiche l'onglet qualité des données.
    """
    st.write("**Métriques de qualité des données :**")
    
    quality_metrics = []
    
    for table_name, df in dataframes.items():
        # Calcul des métriques de qualité
        total_cells = len(df) * len(df.columns)
        null_cells = df.isnull().sum().sum()
        completeness = (1 - null_cells / total_cells) * 100 if total_cells > 0 else 0
        
        quality_metrics.append({
            'Table': table_name,
            'Lignes': len(df),
            'Colonnes': len(df.columns),
            'Cellules vides': null_cells,
            'Complétude (%)': round(completeness, 1)
        })
    
    quality_df = pd.DataFrame(quality_metrics)
    st.dataframe(quality_df, use_container_width=True)
    
    # Graphique de complétude
    fig_quality = px.bar(
        quality_df,
        x='Table',
        y='Complétude (%)',
        title="Complétude des données par table",
        color='Complétude (%)',
        color_continuous_scale='RdYlGn'
    )
    fig_quality.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig_quality, use_container_width=True)

def display_export_tab(dataframes: Dict[str, pd.DataFrame]):
    """
    Affiche l'onglet export.
    """
    st.write("**Fichiers générés :**")
    
    data_manager = get_data_manager()
    available_files = data_manager.list_available_files()
    
    if available_files['data']:
        st.write("📁 **Fichiers de données :**")
        for filename in available_files['data']:
            file_info = data_manager.get_file_info(filename)
            if file_info:
                col1, col2, col3 = st.columns([3, 1, 1])
                with col1:
                    st.write(f"📄 {filename}")
                with col2:
                    st.write(f"{file_info['size'] / 1024:.1f} KB")
                with col3:
                    # Bouton de téléchargement
                    with open(file_info['path'], 'rb') as f:
                        st.download_button(
                            "⬇️",
                            f.read(),
                            filename,
                            mime='text/csv',
                            key=f"download_{filename}"
                        )
    else:
        st.info("Aucun fichier de données disponible.")
    
    # Option d'export en Excel
    if st.button("📊 Exporter tout en Excel"):
        export_to_excel(dataframes)

def export_to_excel(dataframes: Dict[str, pd.DataFrame]):
    """
    Exporte tous les DataFrames en un fichier Excel.
    """
    try:
        from io import BytesIO
        import xlsxwriter
        
        output = BytesIO()
        
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            for table_name, df in dataframes.items():
                # Limiter le nom de la feuille à 31 caractères
                sheet_name = table_name[:31]
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        output.seek(0)
        
        st.download_button(
            "📥 Télécharger le fichier Excel",
            output.getvalue(),
            f"donnees_ecl_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
            mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
        st.success("✅ Fichier Excel généré avec succès !")
        
    except Exception as e:
        st.error(f"❌ Erreur lors de l'export Excel : {str(e)}")

