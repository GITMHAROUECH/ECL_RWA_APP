#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Application web ECL IFRS 9 - Version simplifiée
===============================================

Version de test pour identifier les problèmes.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
import logging

# Configuration de la page
st.set_page_config(
    page_title="ECL IFRS 9 - Test",
    page_icon="📊",
    layout="wide"
)

def main():
    """
    Fonction principale de test.
    """
    st.title("📊 ECL IFRS 9 - Application de Test")
    st.write("Cette application teste les fonctionnalités de base.")
    
    # Test des imports
    st.header("🔧 Test des imports")
    
    try:
        import pandas as pd
        st.success("✅ Pandas importé avec succès")
        st.write(f"Version Pandas: {pd.__version__}")
    except Exception as e:
        st.error(f"❌ Erreur import Pandas: {e}")
    
    try:
        import plotly.express as px
        st.success("✅ Plotly importé avec succès")
    except Exception as e:
        st.error(f"❌ Erreur import Plotly: {e}")
    
    try:
        import matplotlib.pyplot as plt
        st.success("✅ Matplotlib importé avec succès")
    except Exception as e:
        st.error(f"❌ Erreur import Matplotlib: {e}")
    
    # Test des modules locaux
    st.header("📦 Test des modules locaux")
    
    try:
        from modules.data_manager import get_data_manager
        dm = get_data_manager()
        st.success("✅ DataManager importé avec succès")
    except Exception as e:
        st.error(f"❌ Erreur import DataManager: {e}")
        st.code(str(e))
    
    # Test simple de données
    st.header("📊 Test de données")
    
    # Créer un DataFrame de test
    test_data = {
        'ID': range(1, 11),
        'Montant': [1000 * i for i in range(1, 11)],
        'Stage': [1, 1, 1, 2, 2, 2, 3, 3, 1, 1]
    }
    
    df_test = pd.DataFrame(test_data)
    st.dataframe(df_test)
    
    # Test de graphique
    try:
        import plotly.express as px
        fig = px.bar(df_test, x='ID', y='Montant', color='Stage', 
                    title="Test de graphique")
        st.plotly_chart(fig, use_container_width=True)
        st.success("✅ Graphique affiché avec succès")
    except Exception as e:
        st.error(f"❌ Erreur graphique: {e}")
    
    # Test de session state
    st.header("💾 Test de session state")
    
    if 'counter' not in st.session_state:
        st.session_state.counter = 0
    
    if st.button("Incrémenter"):
        st.session_state.counter += 1
    
    st.write(f"Compteur: {st.session_state.counter}")

if __name__ == "__main__":
    main()

