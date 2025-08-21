#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Gestionnaire de données pour l'application ECL
==============================================

Ce module fournit une couche d'abstraction pour la gestion des données,
permettant de basculer facilement entre le stockage CSV (MVP) et PostgreSQL.
"""

import os
import pandas as pd
import logging
from datetime import datetime
from typing import Optional, Dict, Any
import streamlit as st

logger = logging.getLogger(__name__)

class DataManager:
    """
    Gestionnaire de données avec abstraction CSV/PostgreSQL.
    """
    
    def __init__(self, storage_type: str = 'csv', data_dir: str = 'data', results_dir: str = 'results'):
        """
        Initialise le gestionnaire de données.
        
        Args:
            storage_type: Type de stockage ('csv' ou 'postgresql')
            data_dir: Répertoire pour les données d'entrée
            results_dir: Répertoire pour les résultats
        """
        self.storage_type = storage_type
        self.data_dir = data_dir
        self.results_dir = results_dir
        
        # Créer les répertoires s'ils n'existent pas
        os.makedirs(data_dir, exist_ok=True)
        os.makedirs(results_dir, exist_ok=True)
        
        logger.info(f"DataManager initialisé avec storage_type={storage_type}")
    
    def save_dataframe(self, df: pd.DataFrame, table_name: str, date_suffix: str = None) -> str:
        """
        Sauvegarde un DataFrame.
        
        Args:
            df: DataFrame à sauvegarder
            table_name: Nom de la table/fichier
            date_suffix: Suffixe de date (optionnel)
            
        Returns:
            Chemin du fichier sauvegardé ou nom de la table
        """
        if self.storage_type == 'csv':
            return self._save_to_csv(df, table_name, date_suffix)
        elif self.storage_type == 'postgresql':
            return self._save_to_postgres(df, table_name)
        else:
            raise ValueError(f"Type de stockage non supporté: {self.storage_type}")
    
    def load_dataframe(self, table_name: str, date_suffix: str = None) -> Optional[pd.DataFrame]:
        """
        Charge un DataFrame.
        
        Args:
            table_name: Nom de la table/fichier
            date_suffix: Suffixe de date (optionnel)
            
        Returns:
            DataFrame chargé ou None si non trouvé
        """
        if self.storage_type == 'csv':
            return self._load_from_csv(table_name, date_suffix)
        elif self.storage_type == 'postgresql':
            return self._load_from_postgres(table_name)
        else:
            raise ValueError(f"Type de stockage non supporté: {self.storage_type}")
    
    def _save_to_csv(self, df: pd.DataFrame, table_name: str, date_suffix: str = None) -> str:
        """Sauvegarde en CSV."""
        if date_suffix:
            filename = f"{table_name}_{date_suffix}.csv"
        else:
            filename = f"{table_name}.csv"
        
        # Déterminer le répertoire selon le type de fichier
        if table_name.startswith(('ECL_', 'RAPPORT_')):
            filepath = os.path.join(self.results_dir, filename)
        else:
            filepath = os.path.join(self.data_dir, filename)
        
        df.to_csv(filepath, index=False)
        logger.info(f"DataFrame sauvegardé: {filepath}")
        return filepath
    
    def _load_from_csv(self, table_name: str, date_suffix: str = None) -> Optional[pd.DataFrame]:
        """Charge depuis CSV."""
        if date_suffix:
            filename = f"{table_name}_{date_suffix}.csv"
        else:
            filename = f"{table_name}.csv"
        
        # Chercher dans les deux répertoires
        for directory in [self.data_dir, self.results_dir]:
            filepath = os.path.join(directory, filename)
            if os.path.exists(filepath):
                try:
                    df = pd.read_csv(filepath)
                    logger.info(f"DataFrame chargé: {filepath}")
                    return df
                except Exception as e:
                    logger.error(f"Erreur lors du chargement de {filepath}: {e}")
                    return None
        
        logger.warning(f"Fichier non trouvé: {filename}")
        return None
    
    def _save_to_postgres(self, df: pd.DataFrame, table_name: str) -> str:
        """Sauvegarde en PostgreSQL (à implémenter)."""
        # TODO: Implémenter la sauvegarde PostgreSQL
        raise NotImplementedError("PostgreSQL non encore implémenté")
    
    def _load_from_postgres(self, table_name: str) -> Optional[pd.DataFrame]:
        """Charge depuis PostgreSQL (à implémenter)."""
        # TODO: Implémenter le chargement PostgreSQL
        raise NotImplementedError("PostgreSQL non encore implémenté")
    
    def list_available_files(self) -> Dict[str, list]:
        """
        Liste les fichiers disponibles.
        
        Returns:
            Dictionnaire avec les fichiers par répertoire
        """
        files = {
            'data': [],
            'results': []
        }
        
        for directory, key in [(self.data_dir, 'data'), (self.results_dir, 'results')]:
            if os.path.exists(directory):
                csv_files = [f for f in os.listdir(directory) if f.endswith('.csv')]
                files[key] = sorted(csv_files)
        
        return files
    
    def get_file_info(self, filename: str) -> Optional[Dict[str, Any]]:
        """
        Obtient les informations sur un fichier.
        
        Args:
            filename: Nom du fichier
            
        Returns:
            Dictionnaire avec les informations du fichier
        """
        for directory in [self.data_dir, self.results_dir]:
            filepath = os.path.join(directory, filename)
            if os.path.exists(filepath):
                stat = os.stat(filepath)
                return {
                    'path': filepath,
                    'size': stat.st_size,
                    'modified': datetime.fromtimestamp(stat.st_mtime),
                    'directory': directory
                }
        return None
    
    def delete_file(self, filename: str) -> bool:
        """
        Supprime un fichier.
        
        Args:
            filename: Nom du fichier à supprimer
            
        Returns:
            True si supprimé avec succès
        """
        for directory in [self.data_dir, self.results_dir]:
            filepath = os.path.join(directory, filename)
            if os.path.exists(filepath):
                try:
                    os.remove(filepath)
                    logger.info(f"Fichier supprimé: {filepath}")
                    return True
                except Exception as e:
                    logger.error(f"Erreur lors de la suppression de {filepath}: {e}")
                    return False
        return False

# Instance globale pour l'application Streamlit
@st.cache_resource
def get_data_manager() -> DataManager:
    """Retourne une instance singleton du DataManager."""
    return DataManager()

