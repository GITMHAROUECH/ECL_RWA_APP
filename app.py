#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Application web ECL IFRS 9
==========================

Application Streamlit pour la démonstration et l'apprentissage du calcul ECL selon IFRS 9.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
import logging
import os
import sys

# Configuration de la page
st.set_page_config(
    page_title="IFRS9 : ECL Calculator (powered by AI)",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import des modules
from modules.etl_module import render_etl_step
from modules.staging_module import render_staging_step
from modules.ecl_module import render_ecl_step
from modules.reporting_module import render_reporting_step

def main():
    """
    Fonction principale de l'application.
    """
    # Titre principal
    st.title("📊 IFRS9- ECL Calculator (IA powered)")
    st.markdown("*Application interactive pour comprendre et calculer les pertes de crédit attendues*")
    
    # Sidebar pour la navigation
    with st.sidebar:
        st.header("🧭 Navigation")
        
        # Sélection de l'étape
        step = st.radio(
            "Choisissez une étape :",
            [
                "🎛️ 1. Simulation ETL",
                "🔄 2. Staging",
                "📊 3. Calcul ECL",
                "📈 4. Reporting"
            ],
            index=0
        )
        
        st.markdown("---")
        
        # Indicateur de progression
        st.subheader("📈 Progression")
        
        # Vérification de l'état de chaque étape
        etl_done = 'etl_dataframes' in st.session_state
        staging_done = 'staging_results' in st.session_state
        ecl_done = 'ecl_results' in st.session_state
        reporting_done = 'reporting_done' in st.session_state
        
        # Affichage des statuts
        st.write(f"{'✅' if etl_done else '⏳'} Simulation ETL")
        st.write(f"{'✅' if staging_done else '⏳'} Staging")
        st.write(f"{'✅' if ecl_done else '⏳'} Calcul ECL")
        st.write(f"{'✅' if reporting_done else '⏳'} Reporting")
        
        # Calcul du pourcentage de progression
        completed_steps = sum([etl_done, staging_done, ecl_done, reporting_done])
        progress_pct = completed_steps / 4
        st.progress(progress_pct)
        st.write(f"Progression : {completed_steps}/4 étapes")
        
        st.markdown("---")
        
        # Informations sur l'application
        with st.expander("ℹ️ À propos"):
            st.markdown("""
            **IFRS9- ECL Calculator **
            
            Cette application permet de comprendre et d'explorer 
            le processus de calcul des pertes de crédit attendues (ECL) 
            selon la norme IFRS 9.
            
            **Fonctionnalités :**
            - Simulation de données bancaires
            - Application des règles de staging
            - Calcul ECL multi-scénarios
            - Visualisations interactives
            - Export des résultats
            
            **Version :** 1.0.0  
            **Développé par :** Moez MHAROUECH
            """)
        
        # Bouton de reset
        if st.button("🔄 Recommencer", help="Efface toutes les données et recommence"):
            reset_application()
    
    # Contenu principal selon l'étape sélectionnée
    if step.startswith("🎛️ 1."):
        render_etl_step()
    elif step.startswith("🔄 2."):
        render_staging_step()
    elif step.startswith("📊 3."):
        render_ecl_step()
    elif step.startswith("📈 4."):
        render_reporting_step()

def reset_application():
    """
    Remet à zéro l'application.
    """
    # Suppression des données de session
    keys_to_remove = [
        'etl_dataframes', 'etl_date', 'etl_params',
        'staging_results', 'staging_stats',
        'ecl_results', 'ecl_stats',
        'reporting_done'
    ]
    
    for key in keys_to_remove:
        if key in st.session_state:
            del st.session_state[key]
    
    st.success("✅ Application remise à zéro !")
    st.rerun()

def display_welcome_message():
    """
    Affiche le message de bienvenue.
    """
    if 'welcome_shown' not in st.session_state:
        st.balloons()
        st.session_state.welcome_shown = True

# CSS personnalisé
def load_custom_css():
    """
    Charge le CSS personnalisé.
    """
    st.markdown("""
    <style>
    .main-header {
        background: linear-gradient(90deg, #1f4e79 0%, #2e7d32 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        margin-bottom: 2rem;
    }
    
    .step-card {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid #1f4e79;
        margin: 1rem 0;
    }
    
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        text-align: center;
    }
    
    .success-message {
        background: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    
    .warning-message {
        background: #fff3cd;
        border: 1px solid #ffeaa7;
        color: #856404;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background-color: #f0f2f6;
    }
    
    /* Progress bar styling */
    .stProgress > div > div > div > div {
        background: linear-gradient(90deg, #1f4e79 0%, #2e7d32 100%);
    }
    </style>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    # Chargement du CSS personnalisé
    load_custom_css()
    
    # Affichage du message de bienvenue
    display_welcome_message()
    
    # Lancement de l'application principale
    main()

