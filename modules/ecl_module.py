#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Module ECL pour l'application Streamlit ECL (Version Corrigée)
============================================================

Ce module fournit l'interface Streamlit pour le calcul ECL.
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

# Import du module ECL original
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from ecl_calculator import ECLCalculator
from modules.data_manager import get_data_manager

logger = logging.getLogger(__name__)

def render_ecl_step():
    """ Affiche l'interface de l'étape calcul ECL. """
    st.header("📊 Étape 3 : Calcul des pertes attendues (ECL)")
    if 'staging_results' not in st.session_state:
        st.warning("⚠️ Veuillez d'abord exécuter les étapes 1 et 2")
        return

    with st.expander("ℹ️ Qu'est-ce que le calcul ECL IFRS 9 ?", expanded=False):
        st.markdown("""
        **Le calcul ECL (Expected Credit Loss)** estime les pertes de crédit attendues...
        """)
    
    display_ecl_configuration()
    
    if st.button("🧮 Calculer les ECL", type="primary", use_container_width=True):
        execute_ecl_calculation()
    
    display_ecl_results()

def display_ecl_configuration():
    """ Affiche la configuration des paramètres ECL. """
    # Cette fonction reste inchangée
    st.subheader("⚙️ Configuration du calcul ECL")
    col1, col2 = st.columns(2)
    with col1:
        st.write("**Paramètres de modélisation :**")
        st.write("*Pondérations des scénarios :*")
        poids_central = st.slider("Scénario central (BASE)", 0.3, 0.7, 0.5, 0.05)
        poids_optimiste = st.slider("Scénario optimiste", 0.1, 0.4, 0.25, 0.05)
        poids_pessimiste = 1.0 - poids_central - poids_optimiste
        st.write(f"Scénario pessimiste : {poids_pessimiste:.2f} (calculé)")
        if abs(poids_central + poids_optimiste + poids_pessimiste - 1.0) > 0.01:
            st.error("⚠️ Les pondérations doivent totaliser 100%")
    with col2:
        st.write("**Paramètres de risque :**")
        facteur_pd_stage2 = st.slider("Facteur PD Stage 2", 1.5, 5.0, 3.0, 0.5)
        facteur_pd_stage3 = st.slider("Facteur PD Stage 3", 5.0, 15.0, 10.0, 1.0)
        lgd_defaut = st.slider("LGD par défaut (%)", 30, 70, 45, 5) / 100
        taux_recouvrement = st.slider("Taux de recouvrement (%)", 10, 50, 25, 5) / 100
    st.session_state.ecl_params = {
        'poids_central': poids_central, 'poids_optimiste': poids_optimiste,
        'poids_pessimiste': poids_pessimiste, 'facteur_pd_stage2': facteur_pd_stage2,
        'facteur_pd_stage3': facteur_pd_stage3, 'lgd_defaut': lgd_defaut,
        'taux_recouvrement': taux_recouvrement
    }

def execute_ecl_calculation():
    """ Exécute le calcul ECL. """
    # Cette fonction reste inchangée
    if 'staging_results' not in st.session_state:
        st.error("❌ Données de staging non disponibles")
        return
    progress_bar = st.progress(0, text="🔄 Initialisation...")
    try:
        ecl_calculator = ECLCalculator(st.session_state.etl_date)
        ecl_calculator.expositions_staged = st.session_state.staging_results.copy()
        progress_bar.progress(30, text="📊 Chargement des paramètres...")
        apply_custom_ecl_parameters(ecl_calculator, st.session_state.ecl_params)
        progress_bar.progress(50, text="🧮 Exécution du calcul...")
        if not ecl_calculator.run():
            st.error("❌ Erreur lors du calcul des composantes ECL")
            return
        progress_bar.progress(90, text="💾 Sauvegarde des résultats...")
        data_manager = get_data_manager()
        rapport_synthese = generate_ecl_summary_report(ecl_calculator)
        data_manager.save_dataframe(ecl_calculator.resultats_ecl, "ECL_RESULTATS_DETAILLES", st.session_state.etl_date)
        data_manager.save_dataframe(rapport_synthese, "ECL_RAPPORT_SYNTHESE", st.session_state.etl_date)
        st.session_state.ecl_results = ecl_calculator.resultats_ecl
        st.session_state.ecl_summary = rapport_synthese
        st.session_state.ecl_calculator = ecl_calculator
        progress_bar.progress(100, text="✅ Terminé !")
        st.success("Calcul ECL terminé avec succès !")
        st.balloons()
    except Exception as e:
        st.error(f"❌ Erreur lors du calcul ECL : {str(e)}")
        logger.error(f"Erreur ECL: {e}", exc_info=True)

def apply_custom_ecl_parameters(ecl_calculator, params):
    """ Applique les paramètres personnalisés au calculateur ECL. """
    # Cette fonction reste inchangée
    ecl_calculator.poids_scenarios = {
        'BASE': params['poids_central'], 'OPTIMISTE': params['poids_optimiste'],
        'PESSIMISTE': params['poids_pessimiste']
    }
    ecl_calculator.facteurs_pd = {1: 1.0, 2: params['facteur_pd_stage2'], 3: params['facteur_pd_stage3']}
    ecl_calculator.lgd_defaut = params['lgd_defaut']
    ecl_calculator.taux_recouvrement = params['taux_recouvrement']

def generate_ecl_summary_report(ecl_calculator):
    """ Génère un rapport de synthèse ECL en utilisant les noms de colonnes corrects. """
    resultats = ecl_calculator.expositions_enrichies
    total_exposition = resultats['MONTANT_RESIDUEL'].sum()
    total_ecl = resultats['ECL_TOTAL'].sum()
    taux_provision_global = (total_ecl / total_exposition * 100) if total_exposition > 0 else 0
    return pd.DataFrame({
        'METRIQUE': ['Total Exposition', 'Total ECL', 'Taux de provision global (%)', 'Nombre d\'expositions', 'ECL moyen par exposition'],
        'VALEUR': [f"{total_exposition:,.0f} €", f"{total_ecl:,.0f} €", f"{taux_provision_global:.2f}", f"{len(resultats):,}", f"{(total_ecl / len(resultats)):,.0f} €" if len(resultats) > 0 else "0 €"]
    })

def display_ecl_results():
    """ Affiche les résultats en utilisant le DataFrame complet et les bons noms de colonnes. """
    if 'ecl_results' not in st.session_state:
        return

    full_results = st.session_state.ecl_calculator.expositions_enrichies
    ecl_summary = st.session_state.ecl_summary
    
    st.subheader("📊 Résultats du calcul ECL")
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📈 Synthèse", "🎯 Par Stage", "📊 Par Produit", "🌊 Waterfall", "📁 Export"])
    
    with tab1:
        display_ecl_summary_tab(ecl_summary, full_results)
    with tab2:
        display_ecl_by_stage_tab(full_results)
    with tab3:
        display_ecl_by_product_tab(full_results)
    with tab4:
        display_ecl_waterfall_tab(full_results)
    with tab5:
        display_ecl_export_tab(full_results)

def display_ecl_summary_tab(summary_df, results_df):
    """ Affiche l'onglet synthèse ECL. """
    total_exposition = results_df['MONTANT_RESIDUEL'].sum()
    total_ecl = results_df['ECL_TOTAL'].sum()  # CORRIGÉ: ECL_TOTAL
    taux_provision = (total_ecl / total_exposition * 100) if total_exposition > 0 else 0
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Exposition", f"{total_exposition:,.0f} €")
    col2.metric("Total ECL", f"{total_ecl:,.0f} €")
    col3.metric("Taux de provision", f"{taux_provision:.2f}%")
    col4.metric("Expositions", f"{len(results_df):,}")
    
    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    ecl_by_stage = results_df.groupby('STAGE_CALCULE')['ECL_TOTAL'].sum().reset_index() # CORRIGÉ
    fig = px.pie(ecl_by_stage, values='ECL_TOTAL', names='STAGE_CALCULE', title="Répartition des ECL par stage")
    st.plotly_chart(fig, use_container_width=True)

def display_ecl_by_stage_tab(results_df):
    """ Affiche l'onglet ECL par stage. """
    stage_stats = results_df.groupby('STAGE_CALCULE').agg({ # CORRIGÉ: STAGE_CALCULE
        'MONTANT_RESIDUEL': ['sum', 'count'],
        'ECL_TOTAL': 'sum', # CORRIGÉ: ECL_TOTAL
        'PD_BASE': 'mean', # CORRIGÉ: PD_BASE
        'LGD_BASE': 'mean' # CORRIGÉ: LGD_BASE
    }).round(2)
    stage_stats.columns = ['Exposition_Total', 'Nb_Expositions', 'ECL_Total', 'PD_Moyenne', 'LGD_Moyenne']
    stage_stats['Taux_Provision'] = (stage_stats['ECL_Total'] / stage_stats['Exposition_Total'] * 100).round(2)
    stage_stats = stage_stats.reset_index()
    
    st.dataframe(stage_stats, use_container_width=True, hide_index=True)
    col1, col2 = st.columns(2)
    with col1:
        fig1 = px.bar(stage_stats, x='STAGE_CALCULE', y=['Exposition_Total', 'ECL_Total'], title="Exposition vs ECL")
        st.plotly_chart(fig1, use_container_width=True)
    with col2:
        fig2 = px.bar(stage_stats, x='STAGE_CALCULE', y='Taux_Provision', title="Taux de provision (%)")
        st.plotly_chart(fig2, use_container_width=True)

def display_ecl_by_product_tab(results_df):
    """ Affiche l'onglet ECL par produit. """
    product_stats = results_df.groupby('TYPE_PRODUIT').agg({
        'MONTANT_RESIDUEL': 'sum',
        'ECL_TOTAL': 'sum' # CORRIGÉ: ECL_TOTAL
    }).reset_index()
    product_stats['Taux_Provision'] = (product_stats['ECL_TOTAL'] / product_stats['MONTANT_RESIDUEL'] * 100).round(2)
    
    st.dataframe(product_stats.sort_values('ECL_TOTAL', ascending=False), use_container_width=True, hide_index=True)
    fig = px.bar(product_stats, x='TYPE_PRODUIT', y='ECL_TOTAL', title="ECL par type de produit")
    st.plotly_chart(fig, use_container_width=True)

def display_ecl_waterfall_tab(results_df):
    """
    Affiche l'onglet waterfall avec le comparatif des ECL bruts, le détail du calcul,
    et le graphique de décomposition final.
    """
    st.subheader("🌊 Décomposition de l'ECL par scénario")

    # --- Section 1: Graphique de comparaison des ECL bruts (non pondérés) ---
    st.write("**Comparaison des ECL bruts (non pondérés) :**")
    
    # Calculer les ECL bruts pour chaque scénario
    ecl_base = results_df['ECL_BASE'].sum()
    ecl_optimiste = results_df['ECL_OPTIMISTE'].sum()
    ecl_pessimiste = results_df['ECL_PESSIMISTE'].sum()
    
    # Créer un DataFrame pour le graphique
    df_scenarios = pd.DataFrame({
        'Scénario': ['Optimiste', 'Base', 'Pessimiste'],
        'ECL (non pondéré)': [ecl_optimiste, ecl_base, ecl_pessimiste]
    })
    
    # Créer le graphique à barres
    fig_unweighted = px.bar(
        df_scenarios,
        x='Scénario',
        y='ECL (non pondéré)',
        title="Comparaison des ECL bruts par scénario",
        color='Scénario',
        color_discrete_map={
            'Optimiste': '#2ca02c',  # Vert
            'Base': '#1f77b4',      # Bleu
            'Pessimiste': '#d62728' # Rouge
        },
        text_auto='.2s'
    )
    fig_unweighted.update_traces(textfont_size=14, textangle=0, textposition="outside", cliponaxis=False)
    st.plotly_chart(fig_unweighted, use_container_width=True)
    
    st.markdown("---")

    # --- Section 2: Détail du calcul des composantes pondérées ---
    st.write("**Calcul des composantes pondérées :**")
    poids = st.session_state.ecl_params
    
    ecl_base_pondere = ecl_base * poids['poids_central']
    ecl_opt_pondere = ecl_optimiste * poids['poids_optimiste']
    ecl_pess_pondere = ecl_pessimiste * poids['poids_pessimiste']

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("##### Scénario de Base")
        st.markdown(f"<p style='font-size:1.1em;'>{ecl_base:,.0f} € x {poids['poids_central']:.0%} =</p>", unsafe_allow_html=True)
        st.markdown(f"<h2>{ecl_base_pondere:,.0f} €</h2>", unsafe_allow_html=True)
    with col2:
        st.markdown("##### Scénario Optimiste")
        st.markdown(f"<p style='font-size:1.1em;'>{ecl_optimiste:,.0f} € x {poids['poids_optimiste']:.0%} =</p>", unsafe_allow_html=True)
        st.markdown(f"<h2>{ecl_opt_pondere:,.0f} €</h2>", unsafe_allow_html=True)
    with col3:
        st.markdown("##### Scénario Pessimiste")
        st.markdown(f"<p style='font-size:1.1em;'>{ecl_pessimiste:,.0f} € x {poids['poids_pessimiste']:.0%} =</p>", unsafe_allow_html=True)
        st.markdown(f"<h2>{ecl_pess_pondere:,.0f} €</h2>", unsafe_allow_html=True)
        
    st.markdown("---")

    # --- Section 3: Graphique Waterfall de la décomposition ---
    st.write("**Graphique de la décomposition :**")
    ecl_total_calcule = ecl_base_pondere + ecl_opt_pondere + ecl_pess_pondere
    
    fig_waterfall = go.Figure(go.Waterfall(
        name="ECL", orientation="v",
        measure=["absolute", "relative", "relative", "total"],
        x=["Composante Base", "Composante Optimiste", "Composante Pessimiste", "ECL Final"],
        y=[ecl_base_pondere, ecl_opt_pondere, ecl_pess_pondere, ecl_total_calcule],
        text=[f"{v:,.0f} €" for v in [ecl_base_pondere, ecl_opt_pondere, ecl_pess_pondere, ecl_total_calcule]],
        connector={"line": {"color": "rgb(63, 63, 63)"}},
    ))
    fig_waterfall.update_layout(
        title="Décomposition de l'ECL par composante de scénario",
        showlegend=False, yaxis_title="Montant ECL (€)"
    )
    st.plotly_chart(fig_waterfall, use_container_width=True)

def display_ecl_export_tab(results_df):
    """ Affiche l'onglet export ECL. """
    st.write("### 📁 Export des résultats")
    st.info("Utilisez les boutons ci-dessous pour télécharger les différents jeux de données générés.")
    
    # Bouton pour les résultats détaillés
    detailed_csv = results_df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="⬇️ Télécharger les résultats détaillés (CSV)",
        data=detailed_csv,
        file_name=f"ecl_detailles_{st.session_state.etl_date}.csv",
        mime="text/csv",
    )