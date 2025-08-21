#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Module Staging pour l'application Streamlit ECL
===============================================

Ce module fournit l'interface Streamlit pour le moteur de staging.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.figure_factory as ff
from datetime import datetime
import logging
from typing import Dict, Any, Optional, List

# Import du module staging original
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from staging_engine import StagingEngine
from modules.data_manager import get_data_manager

logger = logging.getLogger(__name__)

def render_staging_step():
    """
    Affiche l'interface de l'étape staging.
    """
    st.header("🔄 Étape 2 : Appariement et staging")
    
    # Vérification des prérequis
    if 'etl_dataframes' not in st.session_state:
        st.warning("⚠️ Veuillez d'abord exécuter l'étape 1 (Simulation ETL)")
        return
    
    # Description pédagogique
    with st.expander("ℹ️ Qu'est-ce que le staging IFRS 9 ?", expanded=False):
        st.markdown("""
        **Le staging IFRS 9** classe les expositions en 3 catégories selon leur risque de crédit :
        
        - **Stage 1** : Expositions saines (ECL 12 mois)
          - Pas de dégradation significative du risque depuis l'octroi
          - Provisions basées sur les pertes attendues à 12 mois
        
        - **Stage 2** : Expositions dégradées (ECL lifetime)
          - Augmentation significative du risque de crédit
          - Provisions basées sur les pertes attendues sur la durée de vie
        
        - **Stage 3** : Expositions en défaut (ECL lifetime + ELBE)
          - Défaut avéré (impayés > 90 jours, restructuration, etc.)
          - Provisions basées sur les pertes attendues et la meilleure estimation
        
        Les règles de staging sont appliquées automatiquement selon des critères prédéfinis.
        """)
    
    # Affichage des règles de staging
    display_staging_rules()
    
    # Bouton d'exécution du staging
    if st.button("🎯 Appliquer les règles de staging", type="primary", use_container_width=True):
        execute_staging()
    
    # Affichage des résultats si disponibles
    display_staging_results()

def display_staging_rules():
    """
    Affiche les règles de staging disponibles.
    """
    st.subheader("📋 Règles de staging")
    
    # Récupération des règles depuis les données ETL
    if 'etl_dataframes' in st.session_state and 'criteres' in st.session_state.etl_dataframes:
        rules_df = st.session_state.etl_dataframes['criteres']
        
        # Tri par priorité décroissante
        rules_df_sorted = rules_df.sort_values('PRIORITE', ascending=False)
        
        # Affichage sous forme de tableau interactif
        st.dataframe(
            rules_df_sorted[['REGLE_ID', 'TYPE_PRODUIT', 'TYPE_CONTREPARTIE', 
                           'CRITERE', 'OPERATEUR', 'VALEUR', 'STAGE_CIBLE', 'PRIORITE']],
            use_container_width=True,
            hide_index=True
        )
        
        # Statistiques sur les règles
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Nombre de règles", len(rules_df))
        with col2:
            stage_3_rules = len(rules_df[rules_df['STAGE_CIBLE'] == 3])
            st.metric("Règles Stage 3", stage_3_rules)
        with col3:
            stage_2_rules = len(rules_df[rules_df['STAGE_CIBLE'] == 2])
            st.metric("Règles Stage 2", stage_2_rules)
    
    else:
        st.info("Les règles de staging seront chargées après l'exécution de l'ETL.")

def execute_staging():
    """
    Exécute le processus de staging.
    """
    if 'etl_dataframes' not in st.session_state:
        st.error("❌ Données ETL non disponibles")
        return
    
    # Barre de progression
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        status_text.text("🔄 Initialisation du moteur de staging...")
        progress_bar.progress(10)
        
        # Récupération de la date ETL
        etl_date = st.session_state.etl_date
        
        # Création du moteur de staging
        staging_engine = StagingEngine(etl_date)
        
        status_text.text("📊 Chargement des expositions enrichies...")
        progress_bar.progress(30)
        
        # Chargement des données depuis la session
        expositions_enrichies = st.session_state.etl_dataframes['expositions_enrichies']
        criteres_staging = st.session_state.etl_dataframes['criteres']
        
        # Assignation directe des DataFrames
        staging_engine.expositions = expositions_enrichies.copy()
        staging_engine.regles_staging = criteres_staging.copy()
        
        # Conversion des types de données
        staging_engine._convert_data_types()
        
        status_text.text("🎯 Application des règles de staging...")
        progress_bar.progress(60)
        
        # Application des règles de staging
        success = staging_engine.appliquer_regles_staging()
        
        if not success:
            st.error("❌ Erreur lors de l'application des règles de staging")
            return
        
        progress_bar.progress(90)
        status_text.text("💾 Sauvegarde des résultats...")
        
        # Sauvegarde des résultats
        data_manager = get_data_manager()
        output_path = data_manager.save_dataframe(
            staging_engine.expositions_staged, 
            "EXPOSITIONS_STAGED", 
            etl_date
        )
        
        # Stockage en session
        st.session_state.staging_results = staging_engine.expositions_staged
        st.session_state.staging_stats = calculate_staging_stats(
            expositions_enrichies, 
            staging_engine.expositions_staged
        )
        
        progress_bar.progress(100)
        status_text.text("✅ Staging terminé avec succès !")
        
        st.success(f"Staging appliqué avec succès ! Fichier sauvegardé : {os.path.basename(output_path)}")
        st.balloons()
        
    except Exception as e:
        st.error(f"❌ Erreur lors du staging : {str(e)}")
        logger.error(f"Erreur staging: {e}")

def calculate_staging_stats(expositions_before: pd.DataFrame, expositions_after: pd.DataFrame) -> Dict[str, Any]:
    """
    Calcule les statistiques de staging.
    """
    stats = {}
    
    # Distribution avant
    if 'STAGE_ACTUEL' in expositions_before.columns:
        stats['before'] = expositions_before['STAGE_ACTUEL'].value_counts().to_dict()
    else:
        stats['before'] = {}
    
    # Distribution après
    if 'STAGE_FINAL' in expositions_after.columns:
        stats['after'] = expositions_after['STAGE_FINAL'].value_counts().to_dict()
    else:
        stats['after'] = {}
    
    # Migrations
    if 'STAGE_ACTUEL' in expositions_after.columns and 'STAGE_FINAL' in expositions_after.columns:
        migrations = expositions_after[
            expositions_after['STAGE_ACTUEL'] != expositions_after['STAGE_FINAL']
        ]
        stats['migrations'] = len(migrations)
        
        # Détail des migrations
        migration_detail = migrations.groupby(['STAGE_ACTUEL', 'STAGE_FINAL']).size().to_dict()
        stats['migration_detail'] = migration_detail
    else:
        stats['migrations'] = 0
        stats['migration_detail'] = {}
    
    # Montants par stage
    if 'MONTANT_RESIDUEL' in expositions_after.columns and 'STAGE_FINAL' in expositions_after.columns:
        montants_stage = expositions_after.groupby('STAGE_FINAL')['MONTANT_RESIDUEL'].sum().to_dict()
        stats['montants_stage'] = montants_stage
    else:
        stats['montants_stage'] = {}
    
    return stats

def display_staging_results():
    """
    Affiche les résultats du staging si disponibles.
    """
    if 'staging_results' not in st.session_state:
        st.info("👆 Cliquez sur 'Appliquer les règles de staging' pour voir les résultats.")
        return
    
    staging_results = st.session_state.staging_results
    staging_stats = st.session_state.staging_stats
    
    st.subheader("📊 Résultats du staging")
    
    # Onglets pour les différentes vues
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Avant/Après", "🔄 Migrations", "📋 Règles appliquées", "💰 Impact financier"])
    
    with tab1:
        display_before_after_tab(staging_stats)
    
    with tab2:
        display_migrations_tab(staging_results, staging_stats)
    
    with tab3:
        display_rules_applied_tab(staging_results)
    
    with tab4:
        display_financial_impact_tab(staging_stats)

def display_before_after_tab(staging_stats: Dict[str, Any]):
    """
    Affiche l'onglet comparaison avant/après.
    """
    col1, col2 = st.columns(2)
    
    # Métriques de comparaison
    before_stats = staging_stats.get('before', {})
    after_stats = staging_stats.get('after', {})
    
    with col1:
        st.write("**Distribution avant staging :**")
        for stage in [1, 2, 3]:
            count = before_stats.get(stage, 0)
            st.metric(f"Stage {stage}", f"{count:,}")
    
    with col2:
        st.write("**Distribution après staging :**")
        for stage in [1, 2, 3]:
            count_before = before_stats.get(stage, 0)
            count_after = after_stats.get(stage, 0)
            delta = count_after - count_before
            st.metric(f"Stage {stage}", f"{count_after:,}", delta=delta)
    
    # Graphique comparatif
    if before_stats and after_stats:
        # Préparation des données pour le graphique
        stages = [1, 2, 3]
        before_counts = [before_stats.get(stage, 0) for stage in stages]
        after_counts = [after_stats.get(stage, 0) for stage in stages]
        
        fig = go.Figure(data=[
            go.Bar(name='Avant staging', x=[f'Stage {s}' for s in stages], y=before_counts),
            go.Bar(name='Après staging', x=[f'Stage {s}' for s in stages], y=after_counts)
        ])
        
        fig.update_layout(
            title="Comparaison des distributions avant/après staging",
            xaxis_title="Stage",
            yaxis_title="Nombre d'expositions",
            barmode='group'
        )
        
        st.plotly_chart(fig, use_container_width=True)

def display_migrations_tab(staging_results: pd.DataFrame, staging_stats: Dict[str, Any]):
    """
    Affiche l'onglet migrations.
    """
    migrations_count = staging_stats.get('migrations', 0)
    migration_detail = staging_stats.get('migration_detail', {})
    
    st.metric("Expositions ayant migré", f"{migrations_count:,}")
    
    if migrations_count > 0:
        # Détail des migrations
        st.write("**Détail des migrations :**")
        
        migration_data = []
        for (stage_from, stage_to), count in migration_detail.items():
            migration_data.append({
                'De': f'Stage {stage_from}',
                'Vers': f'Stage {stage_to}',
                'Nombre': count
            })
        
        if migration_data:
            migration_df = pd.DataFrame(migration_data)
            st.dataframe(migration_df, use_container_width=True, hide_index=True)
            
            # Graphique Sankey pour les migrations
            create_sankey_diagram(migration_detail)
        
        # Table des expositions migrées
        if 'STAGE_ACTUEL' in staging_results.columns and 'STAGE_FINAL' in staging_results.columns:
            migrated_expositions = staging_results[
                staging_results['STAGE_ACTUEL'] != staging_results['STAGE_FINAL']
            ]
            
            if len(migrated_expositions) > 0:
                st.write("**Expositions ayant migré (échantillon) :**")
                display_columns = ['EXPOSITION_ID', 'TYPE_PRODUIT', 'TYPE_CONTREPARTIE', 
                                 'STAGE_ACTUEL', 'STAGE_FINAL', 'MONTANT_RESIDUEL']
                available_columns = [col for col in display_columns if col in migrated_expositions.columns]
                
                st.dataframe(
                    migrated_expositions[available_columns].head(20),
                    use_container_width=True,
                    hide_index=True
                )
    else:
        st.info("Aucune migration détectée.")

def create_sankey_diagram(migration_detail: Dict):
    """
    Crée un diagramme Sankey pour les migrations.
    """
    if not migration_detail:
        return
    
    # Préparation des données pour Sankey
    source = []
    target = []
    value = []
    
    # Mapping des stages
    stage_mapping = {1: 0, 2: 1, 3: 2}  # Stage 1 -> index 0, etc.
    
    for (stage_from, stage_to), count in migration_detail.items():
        source.append(stage_mapping[stage_from])
        target.append(stage_mapping[stage_to] + 3)  # Décalage pour les stages de destination
        value.append(count)
    
    # Labels
    labels = ['Stage 1 (avant)', 'Stage 2 (avant)', 'Stage 3 (avant)',
              'Stage 1 (après)', 'Stage 2 (après)', 'Stage 3 (après)']
    
    # Couleurs
    colors = ['rgba(31, 78, 121, 0.8)', 'rgba(255, 124, 0, 0.8)', 'rgba(214, 39, 40, 0.8)',
              'rgba(31, 78, 121, 0.8)', 'rgba(255, 124, 0, 0.8)', 'rgba(214, 39, 40, 0.8)']
    
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15,
            thickness=20,
            line=dict(color="black", width=0.5),
            label=labels,
            color=colors
        ),
        link=dict(
            source=source,
            target=target,
            value=value
        )
    )])
    
    fig.update_layout(
        title_text="Flux des migrations entre stages",
        font_size=10
    )
    
    st.plotly_chart(fig, use_container_width=True)

def display_rules_applied_tab(staging_results: pd.DataFrame):
    """
    Affiche l'onglet règles appliquées.
    """
    st.write("**Statistiques sur l'application des règles :**")
    
    # Analyse des changements de stage
    if 'STAGE_ACTUEL' in staging_results.columns and 'STAGE_FINAL' in staging_results.columns:
        # Expositions par type de produit et stage final
        if 'TYPE_PRODUIT' in staging_results.columns:
            product_stage_stats = staging_results.groupby(['TYPE_PRODUIT', 'STAGE_FINAL']).size().reset_index(name='count')
            
            fig = px.bar(
                product_stage_stats,
                x='TYPE_PRODUIT',
                y='count',
                color='STAGE_FINAL',
                title="Distribution des stages finaux par type de produit",
                labels={'count': 'Nombre d\'expositions', 'TYPE_PRODUIT': 'Type de produit'}
            )
            fig.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)
        
        # Heatmap des transitions
        transition_matrix = pd.crosstab(
            staging_results['STAGE_ACTUEL'], 
            staging_results['STAGE_FINAL'],
            margins=True
        )
        
        fig = px.imshow(
            transition_matrix.iloc[:-1, :-1],  # Exclure les totaux
            title="Matrice de transition entre stages",
            labels=dict(x="Stage final", y="Stage initial", color="Nombre"),
            x=[f'Stage {i}' for i in transition_matrix.columns[:-1]],
            y=[f'Stage {i}' for i in transition_matrix.index[:-1]]
        )
        st.plotly_chart(fig, use_container_width=True)

def display_financial_impact_tab(staging_stats: Dict[str, Any]):
    """
    Affiche l'onglet impact financier.
    """
    montants_stage = staging_stats.get('montants_stage', {})
    
    if montants_stage:
        st.write("**Montants par stage final :**")
        
        # Métriques
        total_amount = sum(montants_stage.values())
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            stage1_amount = montants_stage.get(1, 0)
            stage1_pct = (stage1_amount / total_amount * 100) if total_amount > 0 else 0
            st.metric("Stage 1", f"{stage1_amount:,.0f} €", f"{stage1_pct:.1f}%")
        
        with col2:
            stage2_amount = montants_stage.get(2, 0)
            stage2_pct = (stage2_amount / total_amount * 100) if total_amount > 0 else 0
            st.metric("Stage 2", f"{stage2_amount:,.0f} €", f"{stage2_pct:.1f}%")
        
        with col3:
            stage3_amount = montants_stage.get(3, 0)
            stage3_pct = (stage3_amount / total_amount * 100) if total_amount > 0 else 0
            st.metric("Stage 3", f"{stage3_amount:,.0f} €", f"{stage3_pct:.1f}%")
        
        with col4:
            st.metric("Total", f"{total_amount:,.0f} €", "100%")
        
        # Graphique en secteurs
        fig = px.pie(
            values=list(montants_stage.values()),
            names=[f'Stage {k}' for k in montants_stage.keys()],
            title="Répartition des montants par stage final"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    else:
        st.info("Données de montants non disponibles.")

def _convert_data_types(staging_engine):
    """
    Convertit les types de données pour le staging engine.
    """
    if staging_engine.expositions is not None:
        # Conversion des colonnes numériques
        colonnes_numeriques = [
            'MONTANT_INITIAL', 'MONTANT_RESIDUEL', 'TAUX_INTERET',
            'JOURS_IMPAYE', 'SCORE', 'STAGE_ACTUEL', 'LTV', 'DEGRADATION_NOTATION'
        ]
        
        for colonne in colonnes_numeriques:
            if colonne in staging_engine.expositions.columns:
                staging_engine.expositions[colonne] = pd.to_numeric(
                    staging_engine.expositions[colonne], errors='coerce'
                )
        
        # Conversion des colonnes booléennes
        colonnes_bool = ['FLAG_RESTRUCTURE', 'FLAG_WATCH_LIST', 'BREACH_COVENANT']
        for colonne in colonnes_bool:
            if colonne in staging_engine.expositions.columns:
                staging_engine.expositions[colonne] = (
                    staging_engine.expositions[colonne]
                    .astype(str)
                    .str.strip()
                    .str.upper()
                    .map({'TRUE': True, 'FALSE': False})
                )

# Monkey patch pour ajouter la méthode de conversion
StagingEngine._convert_data_types = _convert_data_types

