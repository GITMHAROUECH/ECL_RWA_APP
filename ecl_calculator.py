#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Calculateur ECL (Expected Credit Loss)
-------------------------------------
Ce module implémente le calculateur d'ECL selon la norme IFRS9,
en utilisant les jeux de données enrichis générés par le processus ETL.

Le calculateur est modulaire et permet de :
1. Attribuer un stage IFRS9 à chaque exposition selon l'arbre de décision
2. Attribuer les paramètres de risque (PD, LGD, CCF) selon le segment
3. Calculer l'ECL pour chaque exposition et chaque scénario
4. Agréger les résultats pour le reporting
"""

import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import json
import matplotlib.pyplot as plt
import seaborn as sns

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("ecl_calculator.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("ECL_Calculator")

# Constantes
DATE_REPORTING = "20250101"
INPUT_DIR = "data"
OUTPUT_DIR = "results"
CONFIG_DIR = "config"

class ECLCalculator:
    """Classe principale du calculateur ECL."""
    
    def __init__(self, date_reporting=DATE_REPORTING, input_dir=INPUT_DIR, output_dir=OUTPUT_DIR):
        """Initialise le calculateur ECL.
        
        Args:
            date_reporting (str): Date de reporting au format YYYYMMDD
            input_dir (str): Répertoire des fichiers d'entrée
            output_dir (str): Répertoire des fichiers de sortie
        """
        self.date_reporting = date_reporting
        self.input_dir = input_dir
        self.output_dir = output_dir
        
        # Dataframes
        self.expositions = None
        self.garanties = None
        self.contreparties = None
        self.notations = None
        self.parametres = None
        self.criteres_staging = None
        self.donnees_macro = None
        self.defauts = None
        self.expositions_enrichies = None
        
        # Résultats
        self.resultats_ecl = None
        self.provisions = None
        
        # Statistiques de traitement
        self.stats = {
            "nb_expositions": 0,
            "nb_stage1": 0,
            "nb_stage2": 0,
            "nb_stage3": 0,
            "montant_total": 0,
            "ecl_total": 0,
            "taux_provision_moyen": 0,
            "temps_execution": 0,
            "date_calcul": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # Créer les répertoires si nécessaires
        self._ensure_directories()
    
    def _ensure_directories(self):
        """Crée les répertoires nécessaires s'ils n'existent pas."""
        for directory in [self.input_dir, self.output_dir, CONFIG_DIR]:
            if not os.path.exists(directory):
                os.makedirs(directory)
                logger.info(f"Répertoire créé: {directory}")
    
    def load_data(self, load_enriched_exposures=True):
        """Charge les données depuis les fichiers CSV."""
        logger.info("Chargement des données...")
        
        try:
            # Charger les expositions enrichies (résultat de l'ETL) de manière conditionnelle
            if load_enriched_exposures:
                self.expositions_enrichies = pd.read_csv(
                    f"{self.input_dir}/ENRICHED_EXPOSITIONS_{self.date_reporting}.csv"
                )
                self.stats["nb_expositions"] = len(self.expositions_enrichies)
                self.stats["montant_total"] = self.expositions_enrichies["MONTANT_RESIDUEL"].sum()

            # Charger TOUJOURS les autres fichiers nécessaires (dépendances)
            self.parametres = pd.read_csv(
                f"{self.input_dir}/SAS_PARAMETRES_{self.date_reporting}.csv"
            )
            
            self.criteres_staging = pd.read_csv(
                f"{self.input_dir}/RISK_STAGING_{self.date_reporting}.csv"
            )
            
            # (Optionnel, mais propre de garder le chargement des autres fichiers ici)
            self.garanties = pd.read_csv(f"{self.input_dir}/CORE_GARANTIES_{self.date_reporting}.csv")
            self.contreparties = pd.read_csv(f"{self.input_dir}/CORE_CONTREPARTIES_{self.date_reporting}.csv")
            self.notations = pd.read_csv(f"{self.input_dir}/MOODY_RATINGS_{self.date_reporting}.csv")
            self.donnees_macro = pd.read_csv(f"{self.input_dir}/MARKET_MACRO_{self.date_reporting}.csv")
            self.defauts = pd.read_csv(f"{self.input_dir}/RISK_DEFAUTS_{self.date_reporting}.csv")
            
            logger.info("Données et/ou dépendances chargées avec succès.")
            return True
            
        except FileNotFoundError as e:
            logger.error(f"Erreur lors du chargement des données: {str(e)}")
            return False
    
    def apply_staging_rules(self):
        """Applique les règles de staging pour déterminer le stage IFRS9 de chaque exposition."""
        logger.info("Application des règles de staging...")
        
        # Copie des expositions pour ne pas modifier l'original
        expositions = self.expositions_enrichies.copy()
        
        # Initialiser tous les stages à 1 par défaut
        expositions["STAGE_CALCULE"] = 1
        
        # Trier les règles par priorité (les plus prioritaires d'abord)
        criteres = self.criteres_staging.sort_values("PRIORITE", ascending=False)
        
        # Appliquer chaque règle
        for _, regle in criteres.iterrows():
            # Filtrer les expositions concernées par la règle
            mask = pd.Series(True, index=expositions.index)
            
            # Filtre par type de produit
            if regle["TYPE_PRODUIT"] != "TOUS":
                mask &= (expositions["TYPE_PRODUIT"] == regle["TYPE_PRODUIT"])
            
            # Filtre par type de contrepartie
            if regle["TYPE_CONTREPARTIE"] != "TOUS":
                mask &= (expositions["TYPE_CONTREPARTIE"] == regle["TYPE_CONTREPARTIE"])
            
            # Appliquer l'opérateur de comparaison sur le critère
            critere = regle["CRITERE"]
            operateur = regle["OPERATEUR"]
            valeur = regle["VALEUR"]
            
            # Vérifier si le critère existe dans les colonnes
            if critere not in expositions.columns:
                logger.warning(f"Critère {critere} non trouvé dans les données, règle ignorée")
                continue
            
            # Convertir la valeur si nécessaire
            if valeur.upper() == "TRUE":
                valeur = True
            elif valeur.upper() == "FALSE":
                valeur = False
            else:
                try:
                    valeur = float(valeur)
                except ValueError:
                    pass  # Garder la valeur comme une chaîne
            
            # Appliquer l'opérateur
            if operateur == "==":
                mask &= (expositions[critere] == valeur)
            elif operateur == "!=":
                mask &= (expositions[critere] != valeur)
            elif operateur == ">":
                mask &= (expositions[critere] > valeur)
            elif operateur == ">=":
                mask &= (expositions[critere] >= valeur)
            elif operateur == "<":
                mask &= (expositions[critere] < valeur)
            elif operateur == "<=":
                mask &= (expositions[critere] <= valeur)
            else:
                logger.warning(f"Opérateur {operateur} non reconnu, règle ignorée")
                continue
            
            # Appliquer le stage cible aux expositions qui respectent la règle
            # Mais uniquement si le stage cible est supérieur au stage actuel
            # (on ne peut pas "améliorer" un stage via les règles)
            expositions.loc[mask & (expositions["STAGE_CALCULE"] < regle["STAGE_CIBLE"]), "STAGE_CALCULE"] = regle["STAGE_CIBLE"]
        
        # Mettre à jour les statistiques
        self.stats["nb_stage1"] = (expositions["STAGE_CALCULE"] == 1).sum()
        self.stats["nb_stage2"] = (expositions["STAGE_CALCULE"] == 2).sum()
        self.stats["nb_stage3"] = (expositions["STAGE_CALCULE"] == 3).sum()
        
        logger.info(f"Staging terminé: {self.stats['nb_stage1']} expositions en Stage 1, "
                   f"{self.stats['nb_stage2']} en Stage 2, {self.stats['nb_stage3']} en Stage 3")
        
        # Mettre à jour les expositions enrichies
        self.expositions_enrichies = expositions
        
        return expositions
    
    def assign_risk_parameters(self):
        """Attribue les paramètres de risque (PD, LGD, CCF) à chaque exposition."""
        logger.info("Attribution des paramètres de risque...")
        
        # Copie des expositions pour ne pas modifier l'original
        expositions = self.expositions_enrichies.copy()
        
        # Initialiser les colonnes de paramètres pour chaque scénario
        scenarios = self.parametres["SCENARIO"].unique()
        
        for scenario in scenarios:
            expositions[f"PD_{scenario}"] = 0.0
            expositions[f"LGD_{scenario}"] = 0.0
            expositions[f"CCF_{scenario}"] = 0.0
            expositions[f"POIDS_{scenario}"] = 0.0
        
        # Pour chaque exposition, trouver les paramètres correspondants
        for idx, exposition in expositions.iterrows():
            type_produit = exposition["TYPE_PRODUIT"]
            type_contrepartie = exposition["TYPE_CONTREPARTIE"]
            notation = exposition["NOTATION"]
            stage = exposition["STAGE_CALCULE"]
            
            # Si la notation est manquante, utiliser une valeur par défaut
            if pd.isna(notation):
                if type_contrepartie == "RETAIL":
                    notation = "SCORE_500_600"  # Score moyen
                else:
                    notation = "BBB"  # Notation moyenne
            
            # Pour chaque scénario, trouver les paramètres correspondants
            for scenario in scenarios:
                # Filtrer les paramètres pour ce segment
                params = self.parametres[
                    (self.parametres["TYPE_PRODUIT"] == type_produit) &
                    (self.parametres["TYPE_CONTREPARTIE"] == type_contrepartie) &
                    (self.parametres["NOTATION"] == notation) &
                    (self.parametres["SCENARIO"] == scenario)
                ]
                
                # Si aucun paramètre exact n'est trouvé, chercher avec des critères plus larges
                if len(params) == 0:
                    # Essayer sans la notation
                    params = self.parametres[
                        (self.parametres["TYPE_PRODUIT"] == type_produit) &
                        (self.parametres["TYPE_CONTREPARTIE"] == type_contrepartie) &
                        (self.parametres["SCENARIO"] == scenario)
                    ]
                
                # Si toujours rien, utiliser des valeurs par défaut
                if len(params) == 0:
                    logger.warning(f"Aucun paramètre trouvé pour {type_produit}, {type_contrepartie}, {notation}, {scenario}. Utilisation de valeurs par défaut.")
                    pd_value = 0.01 if stage == 1 else 0.05
                    lgd_value = 0.45
                    ccf_value = 1.0
                    poids = 0.6 if scenario == "BASE" else 0.2
                else:
                    # Prendre le premier ensemble de paramètres trouvé
                    param = params.iloc[0]
                    
                    # Sélectionner PD selon le stage
                    if stage == 1:
                        pd_value = param["PD_12M"]
                    else:  # Stage 2 ou 3
                        pd_value = param["PD_LIFETIME"]
                    
                    lgd_value = param["LGD"]
                    ccf_value = param["CCF"]
                    poids = param["POIDS_SCENARIO"]
                
                # Attribuer les paramètres
                expositions.at[idx, f"PD_{scenario}"] = pd_value
                expositions.at[idx, f"LGD_{scenario}"] = lgd_value
                expositions.at[idx, f"CCF_{scenario}"] = ccf_value
                expositions.at[idx, f"POIDS_{scenario}"] = poids
        
        # Mettre à jour les expositions enrichies
        self.expositions_enrichies = expositions
        
        logger.info("Attribution des paramètres de risque terminée")
        
        return expositions
    
    def calculate_ecl(self):
        """Calcule l'ECL pour chaque exposition et chaque scénario."""
        logger.info("Calcul de l'ECL...")
        
        # Copie des expositions pour ne pas modifier l'original
        expositions = self.expositions_enrichies.copy()
        
        # Récupérer la liste des scénarios
        scenarios = [col.replace("PD_", "") for col in expositions.columns if col.startswith("PD_")]
        
        # Calculer l'EAD (Exposure at Default)
        # Utiliser le CCF du premier scénario (généralement BASE)
        if len(scenarios) > 0:
            first_scenario = scenarios[0]
            expositions["EAD"] = expositions.apply(
                lambda row: row["MONTANT_RESIDUEL"] * row[f"CCF_{first_scenario}"] if pd.notna(row[f"CCF_{first_scenario}"]) else row["MONTANT_RESIDUEL"],
                axis=1
            )
        else:
            # Si aucun scénario, utiliser le montant résiduel
            expositions["EAD"] = expositions["MONTANT_RESIDUEL"]
        
        # Calculer l'ECL pour chaque scénario
        for scenario in scenarios:
            expositions[f"ECL_{scenario}"] = expositions.apply(
                lambda row: (row["EAD"] * row[f"PD_{scenario}"] * row[f"LGD_{scenario}"]) 
                if pd.notna(row[f"PD_{scenario}"]) and pd.notna(row[f"LGD_{scenario}"]) else 0,
                axis=1
            )
        
        # Calculer l'ECL total pondéré
        expositions["ECL_TOTAL"] = 0
        for scenario in scenarios:
            poids_col = f"POIDS_{scenario}"
            ecl_col = f"ECL_{scenario}"
            if poids_col in expositions.columns and ecl_col in expositions.columns:
                expositions["ECL_TOTAL"] += expositions[ecl_col] * expositions[poids_col]
        
        # Calculer le taux d'ECL (éviter la division par zéro)
        expositions["ECL_TAUX"] = expositions.apply(
            lambda row: row["ECL_TOTAL"] / row["EAD"] if row["EAD"] > 0 else 0,
            axis=1
        )
        
        # Mettre à jour les statistiques
        self.stats["ecl_total"] = expositions["ECL_TOTAL"].sum()
        self.stats["taux_provision_moyen"] = self.stats["ecl_total"] / self.stats["montant_total"] if self.stats["montant_total"] > 0 else 0
        
        logger.info(f"Calcul ECL terminé: ECL total = {self.stats['ecl_total']:.2f}, "
                   f"Taux moyen = {self.stats['taux_provision_moyen']:.4%}")
        
        # Mettre à jour les expositions enrichies
        self.expositions_enrichies = expositions
        
        return expositions
    
    def generate_detailed_ecl_csv(self):
        """Génère un fichier CSV détaillé avec le calcul ECL pour chaque exposition."""
        logger.info("Génération du fichier ECL détaillé...")
        
        # Récupérer tous les scénarios
        scenarios = [col.replace("PD_", "") for col in self.expositions_enrichies.columns if col.startswith("PD_")]
        
        # Préparer le DataFrame détaillé
        detailed_ecl = self.expositions_enrichies.copy()

        print("Colonnes disponibles :", self.expositions_enrichies.columns)
        
        # Sélectionner et réorganiser les colonnes importantes
        colonnes_principales = [
            "EXPOSITION_ID", "CONTREPARTIE_ID", 
            "TYPE_PRODUIT", "TYPE_CONTREPARTIE", "SEGMENT",
            "MONTANT_INITIAL", "MONTANT_RESIDUEL", "DEVISE",
            "STAGE_CALCULE", "EAD", "NOTATION"
        ]
        
        # Ajouter les colonnes par scénario
        colonnes_scenarios = []
        for scenario in scenarios:
            colonnes_scenarios.extend([
                f"PD_{scenario}", f"LGD_{scenario}", f"CCF_{scenario}", 
                f"ECL_{scenario}", f"POIDS_{scenario}"
            ])
        
        # Colonnes finales
        colonnes_finales = ["ECL_TOTAL", "ECL_TAUX", "DATE_CALCUL"]
        
        # Combiner toutes les colonnes
        colonnes_export = []
        for col in colonnes_principales:
            if col in detailed_ecl.columns:
                colonnes_export.append(col)
        
        for col in colonnes_scenarios:
            if col in detailed_ecl.columns:
                colonnes_export.append(col)
        
        for col in colonnes_finales:
            if col in detailed_ecl.columns:
                colonnes_export.append(col)
        
        # Créer le DataFrame final
        ecl_detailed = detailed_ecl[colonnes_export].copy()
        
        # Ajouter des métadonnées
        ecl_detailed["DATE_CALCUL"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ecl_detailed["DATE_REPORTING"] = datetime.strptime(self.date_reporting, "%Y%m%d").strftime("%Y-%m-%d")

        # Ajouter des SCENARIOS/ PERIOD 

        # Conversion de la date de reporting
        date_reporting_obj = datetime.strptime(self.date_reporting, "%Y%m%d")

        # SCENARIO : "ECLYYYY", sauf en janvier où on prend l'année précédente
        scenario_year = date_reporting_obj.year - 1 if date_reporting_obj.month == 1 else date_reporting_obj.year
        ecl_detailed["SCENARIO"] = f"ECL{scenario_year}"

        # PERIOD : mois précédent au format MM
        first_day_of_month = date_reporting_obj.replace(day=1)
        last_month = first_day_of_month - timedelta(days=1)
        ecl_detailed["PERIOD"] = last_month.strftime("%m")

        
        
        # Formater les colonnes numériques
        colonnes_numeriques = ["MONTANT_INITIAL", "MONTANT_RESIDUEL", "EAD", "ECL_TOTAL"]
        for col in colonnes_numeriques:
            if col in ecl_detailed.columns:
                try:
                    # Convertir en numérique d'abord, puis arrondir
                    ecl_detailed[col] = pd.to_numeric(ecl_detailed[col], errors='coerce')
                    ecl_detailed[col] = ecl_detailed[col].fillna(0).round(2)
                except Exception as e:
                    logger.warning(f"Erreur formatage colonne {col}: {e}")
        
        # Formater les taux
        colonnes_taux = [col for col in ecl_detailed.columns if col.startswith("PD_") or col.startswith("LGD_") or col == "ECL_TAUX"]
        for col in colonnes_taux:
            if col in ecl_detailed.columns:
                try:
                    # Convertir en numérique d'abord, puis arrondir
                    ecl_detailed[col] = pd.to_numeric(ecl_detailed[col], errors='coerce')
                    ecl_detailed[col] = ecl_detailed[col].fillna(0).round(6)
                except Exception as e:
                    logger.warning(f"Erreur formatage colonne taux {col}: {e}")
        
        # Sauvegarder le fichier détaillé
        filename = f"{self.output_dir}/ECL_DETAILED_{self.date_reporting}.csv"
        ecl_detailed.to_csv(filename, index=False)
        
        logger.info(f"Fichier ECL détaillé généré: {filename}")
        return ecl_detailed
    
    def generate_segment_ecl_csv(self):
        """Génère un fichier CSV avec le calcul ECL agrégé par segment."""
        logger.info("Génération du fichier ECL par segment...")
        
        # Récupérer tous les scénarios
        scenarios = [col.replace("PD_", "") for col in self.expositions_enrichies.columns if col.startswith("PD_")]
        
        # Définir les dimensions de segmentation
        dimensions = [
            "TYPE_PRODUIT", "TYPE_CONTREPARTIE", "SEGMENT", "STAGE_CALCULE", 
            "PAYS", "DEVISE", "SECTEUR_ACTIVITE"
        ]
        
        # Filtrer les dimensions qui existent dans les données
        dimensions_existantes = [dim for dim in dimensions if dim in self.expositions_enrichies.columns]
        
        # Agrégation par segment
        agg_dict = {
            "EXPOSITION_ID": "count",
            "MONTANT_RESIDUEL": "sum",
            "EAD": "sum",
            "ECL_TOTAL": "sum"
        }
        
        # Ajouter l'agrégation pour chaque scénario
        for scenario in scenarios:
            if f"ECL_{scenario}" in self.expositions_enrichies.columns:
                agg_dict[f"ECL_{scenario}"] = "sum"
            if f"PD_{scenario}" in self.expositions_enrichies.columns:
                agg_dict[f"PD_{scenario}"] = "mean"
            if f"LGD_{scenario}" in self.expositions_enrichies.columns:
                agg_dict[f"LGD_{scenario}"] = "mean"
        
        # Effectuer l'agrégation
        segment_ecl = self.expositions_enrichies.groupby(dimensions_existantes).agg(agg_dict).reset_index()
        
        # Renommer les colonnes (seulement si elles existent)
        rename_dict = {
            "EXPOSITION_ID": "NOMBRE_EXPOSITIONS",
            "MONTANT_RESIDUEL": "EXPOSITION_BRUTE",
            "EAD": "EXPOSITION_NETTE",
            "ECL_TOTAL": "ECL_TOTAL"
        }
        
        # Filtrer les colonnes qui existent vraiment
        rename_dict_filtered = {k: v for k, v in rename_dict.items() if k in segment_ecl.columns}
        segment_ecl.rename(columns=rename_dict_filtered, inplace=True)
        
        # Calculer les taux de provision (éviter la division par zéro)
        if "ECL_TOTAL" in segment_ecl.columns and "EXPOSITION_NETTE" in segment_ecl.columns:
            segment_ecl["TAUX_PROVISION"] = segment_ecl.apply(
                lambda row: row["ECL_TOTAL"] / row["EXPOSITION_NETTE"] if row["EXPOSITION_NETTE"] > 0 else 0,
                axis=1
            )
        else:
            segment_ecl["TAUX_PROVISION"] = 0.0
        
        # Calculer les concentrations (éviter la division par zéro)
        if "EXPOSITION_NETTE" in segment_ecl.columns and "ECL_TOTAL" in segment_ecl.columns:
            total_exposition = segment_ecl["EXPOSITION_NETTE"].sum()
            total_ecl = segment_ecl["ECL_TOTAL"].sum()
            
            if total_exposition > 0:
                segment_ecl["CONCENTRATION_EXPOSITION"] = segment_ecl["EXPOSITION_NETTE"] / total_exposition
            else:
                segment_ecl["CONCENTRATION_EXPOSITION"] = 0.0
                
            if total_ecl > 0:
                segment_ecl["CONCENTRATION_ECL"] = segment_ecl["ECL_TOTAL"] / total_ecl
            else:
                segment_ecl["CONCENTRATION_ECL"] = 0.0
        else:
            segment_ecl["CONCENTRATION_EXPOSITION"] = 0.0
            segment_ecl["CONCENTRATION_ECL"] = 0.0
        
        # Ajouter les métadonnées
        segment_ecl["DATE_CALCUL"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        segment_ecl["DATE_REPORTING"] = datetime.strptime(self.date_reporting, "%Y%m%d").strftime("%Y-%m-%d")
        
        # Calculer l'ECL par scénario et sa contribution
        for scenario in scenarios:
            if f"ECL_{scenario}" in segment_ecl.columns:
                segment_ecl[f"TAUX_PROVISION_{scenario}"] = segment_ecl[f"ECL_{scenario}"] / segment_ecl["EXPOSITION_NETTE"]
                segment_ecl[f"CONTRIBUTION_{scenario}"] = segment_ecl[f"ECL_{scenario}"] / segment_ecl["ECL_TOTAL"]
        
        # Trier par ECL décroissant
        segment_ecl = segment_ecl.sort_values("ECL_TOTAL", ascending=False)
        
        # Formater les colonnes numériques
        colonnes_montants = ["EXPOSITION_BRUTE", "EXPOSITION_NETTE", "ECL_TOTAL"]
        for col in colonnes_montants:
            if col in segment_ecl.columns:
                segment_ecl[col] = segment_ecl[col].round(2)
        
        # Formater les taux et concentrations
        colonnes_taux = [col for col in segment_ecl.columns if "TAUX" in col or "CONCENTRATION" in col or "CONTRIBUTION" in col]
        for col in colonnes_taux:
            if col in segment_ecl.columns:
                segment_ecl[col] = segment_ecl[col].round(6)
        
        # Sauvegarder le fichier par segment
        filename = f"{self.output_dir}/ECL_BY_SEGMENT_{self.date_reporting}.csv"
        segment_ecl.to_csv(filename, index=False)
        
        logger.info(f"Fichier ECL par segment généré: {filename}")
        return segment_ecl
    
    def aggregate_results(self):
        """Agrège les résultats pour le reporting."""
        logger.info("Agrégation des résultats...")
        
        # Préparer les résultats ECL par exposition
        resultats_ecl = self.expositions_enrichies[[
            "EXPOSITION_ID", "MONTANT_RESIDUEL", "STAGE_CALCULE", "EAD", # <-- AJOUTÉ ICI
            "PD_BASE", "LGD_BASE", "ECL_BASE", "ECL_TOTAL", "ECL_TAUX"
        ]].copy()
        
        resultats_ecl.rename(columns={
            "STAGE_CALCULE": "STAGE"
        }, inplace=True)
        
        resultats_ecl["DATE_CALCUL"] = datetime.now().strftime("%Y-%m-%d")
        resultats_ecl["SCENARIO"] = "BASE"  # Scénario principal
        
        # Agréger les provisions par type de produit, type de contrepartie et stage
        provisions = self.expositions_enrichies.groupby(
            ["TYPE_PRODUIT", "TYPE_CONTREPARTIE", "STAGE_CALCULE"]
        ).agg({
            "EXPOSITION_ID": "count",
            "EAD": "sum",
            "ECL_TOTAL": "sum"
        }).reset_index()
        
        provisions.rename(columns={
            "STAGE_CALCULE": "STAGE",
            "EXPOSITION_ID": "NOMBRE_EXPOSITIONS",
            "EAD": "EXPOSITION_TOTALE",
            "ECL_TOTAL": "PROVISION_TOTALE"
        }, inplace=True)
        
        provisions["DATE_REPORTING"] = datetime.strptime(self.date_reporting, "%Y%m%d").strftime("%Y-%m-%d")
        provisions["TAUX_PROVISION"] = provisions["PROVISION_TOTALE"] / provisions["EXPOSITION_TOTALE"]
        
        # Sauvegarder les résultats
        self.resultats_ecl = resultats_ecl
        self.provisions = provisions
        
        # Sauvegarder les fichiers
        self._ensure_directories()
        resultats_ecl.to_csv(f"{self.output_dir}/ECL_RESULTATS_{self.date_reporting}.csv", index=False)
        provisions.to_csv(f"{self.output_dir}/ECL_PROVISIONS_{self.date_reporting}.csv", index=False)
        
        # Générer les fichiers CSV détaillés
        self.generate_detailed_ecl_csv()
        self.generate_segment_ecl_csv()
        
        # Sauvegarder les statistiques
        
        def convert_numpy(obj):
            if isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            return str(obj)  # fallback
        
       
        with open(f"{self.output_dir}/ECL_STATS_{self.date_reporting}.json", "w") as f:
            json.dump(self.stats, f, indent=4, default=convert_numpy)
        
        logger.info("Agrégation des résultats terminée")
        
        return resultats_ecl, provisions
    
    def generate_visualizations(self):
        """Génère des visualisations pour le dashboard."""
        logger.info("Génération des visualisations...")
        
        # Créer le répertoire pour les visualisations
        viz_dir = f"{self.output_dir}/visualizations"
        if not os.path.exists(viz_dir):
            os.makedirs(viz_dir)
        
        # 1. Distribution des expositions par stage
        plt.figure(figsize=(10, 6))
        stage_counts = self.expositions_enrichies["STAGE_CALCULE"].value_counts().sort_index()
        sns.barplot(x=stage_counts.index, y=stage_counts.values)
        plt.title("Distribution des expositions par stage")
        plt.xlabel("Stage")
        plt.ylabel("Nombre d'expositions")
        plt.savefig(f"{viz_dir}/distribution_stages.png")
        plt.close()
        
        # 2. ECL par type de produit
        plt.figure(figsize=(12, 8))
        ecl_by_product = self.expositions_enrichies.groupby("TYPE_PRODUIT")["ECL_TOTAL"].sum().sort_values(ascending=False)
        sns.barplot(x=ecl_by_product.values, y=ecl_by_product.index)
        plt.title("ECL total par type de produit")
        plt.xlabel("ECL")
        plt.ylabel("Type de produit")
        plt.tight_layout()
        plt.savefig(f"{viz_dir}/ecl_by_product.png")
        plt.close()
        
        # 3. Taux de provision par stage
        plt.figure(figsize=(10, 6))
        provision_rate = self.provisions.groupby("STAGE").agg({
            "PROVISION_TOTALE": "sum",
            "EXPOSITION_TOTALE": "sum"
        })
        provision_rate["TAUX"] = provision_rate["PROVISION_TOTALE"] / provision_rate["EXPOSITION_TOTALE"]
        sns.barplot(x=provision_rate.index, y=provision_rate["TAUX"])
        plt.title("Taux de provision par stage")
        plt.xlabel("Stage")
        plt.ylabel("Taux de provision")
        plt.savefig(f"{viz_dir}/provision_rate_by_stage.png")
        plt.close()
        
        # 4. Comparaison des scénarios
        plt.figure(figsize=(10, 6))
        scenarios = [col.replace("ECL_", "") for col in self.expositions_enrichies.columns if col.startswith("ECL_") and col != "ECL_TOTAL" and col != "ECL_TAUX"]
        ecl_by_scenario = [self.expositions_enrichies[f"ECL_{scenario}"].sum() for scenario in scenarios]
        sns.barplot(x=scenarios, y=ecl_by_scenario)
        plt.title("ECL total par scénario")
        plt.xlabel("Scénario")
        plt.ylabel("ECL")
        plt.savefig(f"{viz_dir}/ecl_by_scenario.png")
        plt.close()
        
        logger.info(f"Visualisations générées dans {viz_dir}")
    
    def run(self):
        """Exécute le processus complet de calcul ECL en utilisant les données déjà stagées."""
        start_time = datetime.now()
        logger.info(f"Démarrage du calcul ECL pour la date de reporting {self.date_reporting}")
        
        try:
            # 1. Charger les dépendances (paramètres, etc.) SANS recharger les expositions
            if not self.load_data(load_enriched_exposures=False):
                return False

            # 2. Utiliser les données déjà chargées et stagées
            self.expositions_enrichies = self.expositions_staged.copy()
            self.stats["nb_expositions"] = len(self.expositions_enrichies)
            self.stats["montant_total"] = self.expositions_enrichies["MONTANT_RESIDUEL"].sum()

            # Renommer STAGE_FINAL en STAGE_CALCULE pour la compatibilité interne
            if 'STAGE_FINAL' in self.expositions_enrichies.columns:
                self.expositions_enrichies.rename(columns={'STAGE_FINAL': 'STAGE_CALCULE'}, inplace=True)
            
            # Mettre à jour les stats de stage
            self.stats["nb_stage1"] = (self.expositions_enrichies["STAGE_CALCULE"] == 1).sum()
            self.stats["nb_stage2"] = (self.expositions_enrichies["STAGE_CALCULE"] == 2).sum()
            self.stats["nb_stage3"] = (self.expositions_enrichies["STAGE_CALCULE"] == 3).sum()
            
            # 3. Attribuer les paramètres de risque
            self.assign_risk_parameters()
            
            # 4. Calculer l'ECL
            self.calculate_ecl()
            
            # 5. Agréger les résultats
            self.aggregate_results()
            
            # 6. Générer les visualisations
            self.generate_visualizations()
            
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            self.stats["temps_execution"] = execution_time
            
            logger.info(f"Calcul ECL terminé en {execution_time:.2f} secondes")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors du calcul ECL: {str(e)}")
            # Pour un meilleur débogage, on peut ajouter le traceback
            import traceback
            logger.error(traceback.format_exc())
            return False

def main():
    """Fonction principale."""
    calculator = ECLCalculator()
    success = calculator.run()
    
    if success:
        logger.info("Processus de calcul ECL terminé avec succès")
    else:
        logger.error("Processus de calcul ECL terminé avec des erreurs")

if __name__ == "__main__":
    main()
