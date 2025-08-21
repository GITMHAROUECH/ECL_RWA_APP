#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Module de staging pour le projet ECL.

Ce module permet d'appliquer des règles de staging aux expositions enrichies
et de générer un fichier avec la colonne STAGE_FINAL.
"""

import os
import sys
import pandas as pd
import numpy as np
import logging
from datetime import datetime
import re

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('staging_engine')

class StagingEngine:
    """
    Moteur d'application des règles de staging aux expositions.
    
    Cette classe permet de charger les expositions enrichies et les règles de staging,
    d'appliquer les règles selon leur priorité, et de générer un fichier de sortie
    avec la colonne STAGE_FINAL.
    """
    
    def __init__(self, date_reference=None):
        """
        Initialise le moteur de staging.
        
        Args:
            date_reference (str, optional): Date de référence au format YYYYMMDD.
                Si None, utilise la date du jour.
        """
        self.date_reference = date_reference or datetime.now().strftime('%Y%m%d')
        self.expositions = None
        self.regles_staging = None
        self.expositions_staged = None
        logger.info(f"Initialisation du moteur de staging pour la date {self.date_reference}")
    
    def charger_expositions(self, chemin_fichier=None):
        """
        Charge les expositions enrichies depuis un fichier CSV.
        
        Args:
            chemin_fichier (str, optional): Chemin vers le fichier d'expositions.
                Si None, utilise le chemin par défaut avec la date de référence.
                
        Returns:
            bool: True si le chargement a réussi, False sinon.
        """
        if chemin_fichier is None:
            chemin_fichier = f"data/ENRICHED_EXPOSITIONS_{self.date_reference}.csv"
        
        try:
            logger.info(f"Chargement des expositions depuis {chemin_fichier}")
            self.expositions = pd.read_csv(chemin_fichier, dtype=str)
            
            # Conversion des colonnes numériques
            colonnes_numeriques = [
                'MONTANT_INITIAL', 'MONTANT_RESIDUEL', 'TAUX_INTERET',
                'JOURS_IMPAYE', 'SCORE', 'STAGE_ACTUEL', 'LTV', 'DEGRADATION_NOTATION'
            ]
            
            for colonne in colonnes_numeriques:
                if colonne in self.expositions.columns:
                    self.expositions[colonne] = pd.to_numeric(
                        self.expositions[colonne], errors='coerce'
                    )
            
            # Conversion des colonnes booléennes
           # Conversion des colonnes booléennes
            colonnes_bool = ['FLAG_RESTRUCTURE', 'FLAG_WATCH_LIST', 'BREACH_COVENANT']
            for colonne in colonnes_bool:
             if colonne in self.expositions.columns:
                 self.expositions[colonne] = (
                 self.expositions[colonne]
                 .astype(str)                   # conversion en chaîne de caractères
                .str.strip()                  # suppression des espaces éventuels
                .str.upper()                  # mise en majuscule pour matcher TRUE/FALSE
                 .map({'TRUE': True, 'FALSE': False})
        )



            
            logger.info(f"Chargement réussi : {len(self.expositions)} expositions")
            return True
        
        except Exception as e:
            logger.error(f"Erreur lors du chargement des expositions : {str(e)}")
            return False
    
    def charger_regles_staging(self, chemin_fichier=None):
        """
        Charge les règles de staging depuis un fichier CSV.
        
        Args:
            chemin_fichier (str, optional): Chemin vers le fichier de règles.
                Si None, utilise le chemin par défaut avec la date de référence.
                
        Returns:
            bool: True si le chargement a réussi, False sinon.
        """
        if chemin_fichier is None:
            chemin_fichier = f"data/RISK_STAGING_{self.date_reference}.csv"
        
        try:
            logger.info(f"Chargement des règles de staging depuis {chemin_fichier}")
            self.regles_staging = pd.read_csv(chemin_fichier)
            
            # Conversion des colonnes numériques
            if 'PRIORITE' in self.regles_staging.columns:
                self.regles_staging['PRIORITE'] = pd.to_numeric(
                    self.regles_staging['PRIORITE'], errors='coerce'
                )
            
            if 'STAGE_CIBLE' in self.regles_staging.columns:
                self.regles_staging['STAGE_CIBLE'] = pd.to_numeric(
                    self.regles_staging['STAGE_CIBLE'], errors='coerce'
                )
            
            # Tri des règles par priorité décroissante
            if 'PRIORITE' in self.regles_staging.columns:
                self.regles_staging = self.regles_staging.sort_values(
                    by='PRIORITE', ascending=False
                )
            
            logger.info(f"Chargement réussi : {len(self.regles_staging)} règles de staging")
            return True
        
        except Exception as e:
            logger.error(f"Erreur lors du chargement des règles de staging : {str(e)}")
            return False
    
    def appliquer_regle(self, regle, exposition):
        """
        Applique une règle de staging à une exposition.
        
        Args:
            regle (pandas.Series): Règle de staging à appliquer.
            exposition (pandas.Series): Exposition à évaluer.
            
        Returns:
            bool: True si la règle s'applique, False sinon.
        """
        # Vérification du type de produit
        if regle['TYPE_PRODUIT'] != 'TOUS' and regle['TYPE_PRODUIT'] != exposition['TYPE_PRODUIT']:
            return False
        
        # Vérification du type de contrepartie
        if regle['TYPE_CONTREPARTIE'] != 'TOUS' and regle['TYPE_CONTREPARTIE'] != exposition['TYPE_CONTREPARTIE']:
            return False
        
        # Vérification du critère
        critere = regle['CRITERE']
        if critere not in exposition:
            logger.warning(f"Critère {critere} non trouvé dans l'exposition")
            return False
        
        # Récupération de la valeur du critère
        valeur_exposition = exposition[critere]
        
        # Conversion de la valeur de comparaison selon le type de la valeur d'exposition
        valeur_regle = regle['VALEUR']
        if isinstance(valeur_exposition, (bool, np.bool_)):
            valeur_regle = (str(valeur_regle).upper() == 'TRUE')
        elif isinstance(valeur_exposition, (int, float)):
            try:
                valeur_regle = float(valeur_regle)
            except ValueError:
                logger.warning(f"Impossible de convertir {valeur_regle} en nombre pour le critère {critere}")
                return False
        
        # Application de l'opérateur
        operateur = regle['OPERATEUR']
        if operateur == '==':
            return valeur_exposition == valeur_regle
        elif operateur == '!=':
            return valeur_exposition != valeur_regle
        elif operateur == '>':
            return valeur_exposition > valeur_regle
        elif operateur == '>=':
            return valeur_exposition >= valeur_regle
        elif operateur == '<':
            return valeur_exposition < valeur_regle
        elif operateur == '<=':
            return valeur_exposition <= valeur_regle
        else:
            logger.warning(f"Opérateur {operateur} non reconnu")
            return False
    
    def appliquer_regles_staging(self):
        """
        Applique les règles de staging à toutes les expositions.
        
        Returns:
            bool: True si l'application a réussi, False sinon.
        """
        if self.expositions is None or self.regles_staging is None:
            logger.error("Les expositions ou les règles de staging n'ont pas été chargées")
            return False
        
        try:
            logger.info("Application des règles de staging aux expositions")
            
            # Copie des expositions pour ajouter la colonne STAGE_FINAL
            self.expositions_staged = self.expositions.copy()
            
            # Initialisation de la colonne STAGE_FINAL avec le STAGE_ACTUEL
            if 'STAGE_ACTUEL' in self.expositions_staged.columns:
                self.expositions_staged['STAGE_FINAL'] = self.expositions_staged['STAGE_ACTUEL']
            else:
                self.expositions_staged['STAGE_FINAL'] = 1  # Stage par défaut
            
            # Application des règles à chaque exposition
            for index, exposition in self.expositions_staged.iterrows():
                for _, regle in self.regles_staging.iterrows():
                    if self.appliquer_regle(regle, exposition):
                        stage_cible = int(regle['STAGE_CIBLE'])
                        stage_actuel = self.expositions_staged.at[index, 'STAGE_FINAL']
                        
                        # On prend le stage le plus élevé
                        if stage_cible > stage_actuel:
                            self.expositions_staged.at[index, 'STAGE_FINAL'] = stage_cible
                            logger.debug(f"Exposition {exposition['EXPOSITION_ID']} : stage {stage_actuel} -> {stage_cible} (règle {regle['REGLE_ID']})")
            
            logger.info(f"Application des règles terminée : {len(self.expositions_staged)} expositions traitées")
            
            # Statistiques sur les stages
            stats = self.expositions_staged['STAGE_FINAL'].value_counts().to_dict()
            logger.info(f"Répartition des stages : {stats}")
            
            return True
        
        except Exception as e:
            logger.error(f"Erreur lors de l'application des règles de staging : {str(e)}")
            return False
    
    def generer_fichier_sortie(self, chemin_fichier=None):
        """
        Génère le fichier de sortie avec la colonne STAGE_FINAL.
        
        Args:
            chemin_fichier (str, optional): Chemin vers le fichier de sortie.
                Si None, utilise le chemin par défaut avec la date de référence.
                
        Returns:
            bool: True si la génération a réussi, False sinon.
        """
        if self.expositions_staged is None:
            logger.error("Les expositions avec staging n'ont pas été générées")
            return False
        
        if chemin_fichier is None:
            chemin_fichier = f"data/EXPOSITIONS_STAGED_{self.date_reference}.csv"
        
        try:
            logger.info(f"Génération du fichier de sortie {chemin_fichier}")
            self.expositions_staged.to_csv(chemin_fichier, index=False)
            logger.info(f"Fichier généré avec succès : {chemin_fichier}")
            return True
        
        except Exception as e:
            logger.error(f"Erreur lors de la génération du fichier de sortie : {str(e)}")
            return False
    
    def executer_pipeline_complet(self, chemin_expositions=None, chemin_regles=None, chemin_sortie=None):
        """
        Exécute le pipeline complet de staging.
        
        Args:
            chemin_expositions (str, optional): Chemin vers le fichier d'expositions.
            chemin_regles (str, optional): Chemin vers le fichier de règles.
            chemin_sortie (str, optional): Chemin vers le fichier de sortie.
            
        Returns:
            bool: True si l'exécution a réussi, False sinon.
        """
        logger.info("Démarrage du pipeline de staging")
        
        # Chargement des expositions
        if not self.charger_expositions(chemin_expositions):
            return False
        
        # Chargement des règles de staging
        if not self.charger_regles_staging(chemin_regles):
            return False
        
        # Application des règles de staging
        if not self.appliquer_regles_staging():
            return False
        
        # Génération du fichier de sortie
        if not self.generer_fichier_sortie(chemin_sortie):
            return False
        
        logger.info("Pipeline de staging terminé avec succès")
        return True


def main():
    """
    Point d'entrée principal du module.
    """
    import argparse
    
    # Parsing des arguments
    parser = argparse.ArgumentParser(description='Moteur de staging pour le projet ECL')
    parser.add_argument('--date', type=str, help='Date de référence au format YYYYMMDD')
    parser.add_argument('--expositions', type=str, help='Chemin vers le fichier d\'expositions')
    parser.add_argument('--regles', type=str, help='Chemin vers le fichier de règles')
    parser.add_argument('--sortie', type=str, help='Chemin vers le fichier de sortie')
    parser.add_argument('--verbose', action='store_true', help='Mode verbeux')
    
    args = parser.parse_args()
    
    # Configuration du niveau de log
    if args.verbose:
        logger.setLevel(logging.DEBUG)
    
    # Création du moteur de staging
    engine = StagingEngine(args.date)
    
    # Exécution du pipeline
    success = engine.executer_pipeline_complet(
        args.expositions, args.regles, args.sortie
    )
    
    # Code de retour
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
