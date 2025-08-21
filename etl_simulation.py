#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Simulation ETL pour le projet ECL
---------------------------------
Ce script simule le processus ETL pour la préparation des données
nécessaires au calcul de l'ECL selon la norme IFRS9.

Il génère des jeux de données synthétiques au format CSV, puis
effectue les transformations nécessaires pour préparer les données
à l'entrée du calculateur ECL.
"""





import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import uuid
import logging

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("etl_simulation.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("ETL_Simulation")

# Constantes
DATE_REPORTING = "20250101"
OUTPUT_DIR = "data"
SEED = 42

# Paramètres de volumétrie
NB_CONTREPARTIES = 1000
NB_EXPOSITIONS = 2500
NB_GARANTIES = 1500

# Listes de valeurs possibles pour les différents champs
TYPES_PRODUIT = [
    "PRET_IMMOBILIER", "PRET_CONSOMMATION", "PRET_ENTREPRISE", 
    "CREDIT_BAIL", "DECOUVERTS", "FACILITE_CREDIT", "CARTE_CREDIT",
    "OBLIGATION_ENTREPRISE", "OBLIGATION_SOUVERAINE", "TITRISATION", 
    "OBLIGATION_SECURISEE", "GARANTIE_FINANCIERE", "LETTRE_CREDIT"
]

TYPES_CONTREPARTIE = ["RETAIL", "CORPORATE", "SOUVERAIN", "FINANCIER"]

SEGMENTS = {
    "RETAIL": ["PARTICULIER", "PROFESSIONNEL", "AGRICULTEUR"],
    "CORPORATE": ["TPE", "PME", "ETI", "GRANDE_ENTREPRISE"],
    "SOUVERAIN": ["ETAT", "COLLECTIVITE", "ORGANISME_PUBLIC"],
    "FINANCIER": ["BANQUE", "ASSURANCE", "FONDS"]
}

PAYS = ["FR", "DE", "IT", "ES", "GB", "US", "CH", "BE", "NL", "LU"]

SECTEURS_ACTIVITE = [
    "AGRICULTURE", "INDUSTRIE", "CONSTRUCTION", "COMMERCE", 
    "TRANSPORT", "HOTELLERIE", "INFORMATION", "FINANCE", 
    "IMMOBILIER", "SERVICES", "ADMINISTRATION", "SANTE", "AUTRES"
]

DEVISES = ["EUR", "USD", "GBP", "CHF"]

TYPES_TAUX = ["FIXE", "VARIABLE"]

PERIODICITES = ["MENSUEL", "TRIMESTRIEL", "SEMESTRIEL", "ANNUEL"]

TYPES_GARANTIE = [
    "HYPOTHEQUE", "NANTISSEMENT", "CAUTION_PERSONNE_PHYSIQUE", 
    "CAUTION_ORGANISME", "GAGE", "SANS_GARANTIE"
]

TYPES_NOTATION = ["INTERNE", "EXTERNE"]

NOTATIONS = {
    "INTERNE": ["AAA", "AA+", "AA", "AA-", "A+", "A", "A-", "BBB+", "BBB", "BBB-", 
                "BB+", "BB", "BB-", "B+", "B", "B-", "CCC+", "CCC", "CCC-", "CC", "C", "D"],
    "EXTERNE": ["Aaa", "Aa1", "Aa2", "Aa3", "A1", "A2", "A3", "Baa1", "Baa2", "Baa3", 
                "Ba1", "Ba2", "Ba3", "B1", "B2", "B3", "Caa1", "Caa2", "Caa3", "Ca", "C"]
}

SOURCES_NOTATION = ["MODELE_INTERNE", "MOODY", "SP", "FITCH"]

SCENARIOS = ["BASE", "OPTIMISTE", "PESSIMISTE"]

POIDS_SCENARIOS = {"BASE": 0.6, "OPTIMISTE": 0.2, "PESSIMISTE": 0.2}

TYPES_DEFAUT = ["IMPAYE_90J", "RESTRUCTURATION", "FAILLITE", "JUGEMENT_EXPERT"]

STATUTS_RECOUVREMENT = ["NON_DEMARRE", "EN_COURS", "TERMINE", "ABANDONNE"]

def ensure_output_dir():
    """Crée le répertoire de sortie s'il n'existe pas."""
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        logger.info(f"Répertoire de sortie créé: {OUTPUT_DIR}")

def generate_id(prefix, number):
    """Génère un identifiant unique avec un préfixe et un numéro."""
    return f"{prefix}{number:06d}"

def random_date(start_date, end_date):
    """Génère une date aléatoire entre start_date et end_date."""
    time_between_dates = end_date - start_date
    days_between_dates = time_between_dates.days
    random_number_of_days = random.randrange(days_between_dates)
    return start_date + timedelta(days=random_number_of_days)

def generate_contreparties():
    """Génère le fichier des contreparties."""
    logger.info("Génération des contreparties...")
    
    data = []
    for i in range(1, NB_CONTREPARTIES + 1):
        type_contrepartie = random.choice(TYPES_CONTREPARTIE)
        segment = random.choice(SEGMENTS[type_contrepartie])
        pays = random.choice(PAYS)
        
        # Secteur d'activité uniquement pour les entreprises
        secteur = random.choice(SECTEURS_ACTIVITE) if type_contrepartie in ["CORPORATE", "FINANCIER"] else None
        
        # Date de début de relation
        date_relation = random_date(
            datetime(2010, 1, 1),
            datetime(2024, 12, 31)
        ).strftime("%Y-%m-%d")
        
        # Revenu annuel selon le type de contrepartie
        if type_contrepartie == "RETAIL":
            revenu = random.uniform(20000, 200000)
        elif type_contrepartie == "CORPORATE":
            if segment == "TPE":
                revenu = random.uniform(100000, 2000000)
            elif segment == "PME":
                revenu = random.uniform(2000000, 50000000)
            elif segment == "ETI":
                revenu = random.uniform(50000000, 1000000000)
            else:  # GRANDE_ENTREPRISE
                revenu = random.uniform(1000000000, 10000000000)
        else:  # SOUVERAIN ou FINANCIER
            revenu = None
        

        
        nombre_produits = random.randint(1, 10)
        
        data.append({
            "CONTREPARTIE_ID": generate_id("CNT", i),
            "TYPE_CONTREPARTIE": type_contrepartie,
            "SEGMENT": segment,
            "PAYS": pays,
            "SECTEUR_ACTIVITE": secteur,
            "DATE_RELATION": date_relation,
            "REVENU_ANNUEL": revenu,
            "NOMBRE_PRODUITS": nombre_produits
        })
    
    df = pd.DataFrame(data)
    filename = f"{OUTPUT_DIR}/CORE_CONTREPARTIES_{DATE_REPORTING}.csv"
    df.to_csv(filename, index=False)
    logger.info(f"Fichier des contreparties généré: {filename}")
    return df

def generate_expositions(contreparties_df):
    """Génère le fichier des expositions."""
    logger.info("Génération des expositions...")
    
    data = []
    contreparties = contreparties_df["CONTREPARTIE_ID"].tolist()
    
    for i in range(1, NB_EXPOSITIONS + 1):
        contrepartie_id = random.choice(contreparties)
        
        # Récupération du type de contrepartie
        contrepartie_row = contreparties_df[contreparties_df["CONTREPARTIE_ID"] == contrepartie_id].iloc[0]
        type_contrepartie = contrepartie_row["TYPE_CONTREPARTIE"]
        
        # Sélection du type de produit en fonction du type de contrepartie
        if type_contrepartie == "RETAIL":
            type_produit = random.choice(TYPES_PRODUIT[:7])  # Produits retail
        elif type_contrepartie == "CORPORATE":
            type_produit = random.choice(TYPES_PRODUIT[:10])  # Produits corporate + retail
        elif type_contrepartie == "SOUVERAIN":
            type_produit = random.choice(TYPES_PRODUIT[7:10])  # Obligations
        else:  # FINANCIER
            type_produit = random.choice(TYPES_PRODUIT)  # Tous les produits
        
        # Date d'octroi
        date_octroi = random_date(
            datetime(2015, 1, 1),
            datetime(2024, 12, 31)
        )
        
        # Date d'échéance selon le type de produit
        if type_produit == "PRET_IMMOBILIER":
            duree_annees = random.randint(15, 30)
        elif type_produit in ["PRET_CONSOMMATION", "PRET_ENTREPRISE"]:
            duree_annees = random.randint(1, 7)
        elif type_produit == "CREDIT_BAIL":
            duree_annees = random.randint(3, 10)
        elif type_produit in ["DECOUVERTS", "FACILITE_CREDIT", "CARTE_CREDIT"]:
            duree_annees = random.randint(1, 5)
        else:  # Obligations et autres
            duree_annees = random.randint(2, 15)
        
        date_echeance = (date_octroi + timedelta(days=365 * duree_annees)).strftime("%Y-%m-%d")
        date_octroi = date_octroi.strftime("%Y-%m-%d")
        
        # Montant initial selon le type de produit
        if type_produit == "PRET_IMMOBILIER":
            montant_initial = random.uniform(50000, 1000000)
        elif type_produit == "PRET_CONSOMMATION":
            montant_initial = random.uniform(1000, 50000)
        elif type_produit == "PRET_ENTREPRISE":
            montant_initial = random.uniform(10000, 5000000)
        elif type_produit == "CREDIT_BAIL":
            montant_initial = random.uniform(5000, 500000)
        elif type_produit in ["DECOUVERTS", "FACILITE_CREDIT", "CARTE_CREDIT"]:
            montant_initial = random.uniform(500, 20000)
        else:  # Obligations et autres
            montant_initial = random.uniform(100000, 10000000)
        
        # Montant résiduel (entre 10% et 100% du montant initial)
        montant_residuel = montant_initial * random.uniform(0.1, 1.0)
        
        devise = random.choice(DEVISES)
        taux_interet = random.uniform(0.005, 0.08)
        type_taux = random.choice(TYPES_TAUX)
        periodicite = random.choice(PERIODICITES)
        
        # Probabilité de défaut
        proba_defaut = random.random()
        if proba_defaut < 0.85:  # 85% en Stage 1
            jours_impaye = random.randint(0, 29)
            flag_restructure = False
            flag_watch_list = random.random() < 0.05  # 5% en watch list
            stage_actuel = 1
        elif proba_defaut < 0.95:  # 10% en Stage 2
            jours_impaye = random.randint(30, 89)
            flag_restructure = random.random() < 0.3  # 30% restructurés
            flag_watch_list = random.random() < 0.7  # 70% en watch list
            stage_actuel = 2
        else:  # 5% en Stage 3
            jours_impaye = random.randint(90, 365)
            flag_restructure = random.random() < 0.7  # 70% restructurés
            flag_watch_list = True
            stage_actuel = 3
        
        data.append({
            "EXPOSITION_ID": generate_id("EXP", i),
            "CONTREPARTIE_ID": contrepartie_id,
            "TYPE_PRODUIT": type_produit,
            "TYPE_CONTREPARTIE": type_contrepartie,
            "DATE_OCTROI": date_octroi,
            "DATE_ECHEANCE": date_echeance,
            "MONTANT_INITIAL": round(montant_initial, 2),
            "MONTANT_RESIDUEL": round(montant_residuel, 2),
            "DEVISE": devise,
            "TAUX_INTERET": round(taux_interet, 4),
            "TYPE_TAUX": type_taux,
            "PERIODICITE": periodicite,
            "JOURS_IMPAYE": jours_impaye,
            "FLAG_RESTRUCTURE": flag_restructure,
            "FLAG_WATCH_LIST": flag_watch_list,
            "STAGE_ACTUEL": stage_actuel
        })
    
    df = pd.DataFrame(data)
    filename = f"{OUTPUT_DIR}/CORE_EXPOSITIONS_{DATE_REPORTING}.csv"
    df.to_csv(filename, index=False)
    logger.info(f"Fichier des expositions généré: {filename}")
    return df

def generate_garanties(expositions_df):
    """Génère le fichier des garanties."""
    logger.info("Génération des garanties...")
    
    data = []
    expositions = expositions_df["EXPOSITION_ID"].tolist()
    
    # Sélection aléatoire des expositions qui auront des garanties
    expositions_avec_garantie = random.sample(expositions, min(NB_GARANTIES, len(expositions)))
    
    for i, exposition_id in enumerate(expositions_avec_garantie, 1):
        # Récupération des informations de l'exposition
        exposition_row = expositions_df[expositions_df["EXPOSITION_ID"] == exposition_id].iloc[0]
        type_produit = exposition_row["TYPE_PRODUIT"]
        montant_residuel = exposition_row["MONTANT_RESIDUEL"]
        
        # Type de garantie selon le type de produit
        if type_produit == "PRET_IMMOBILIER":
            type_garantie = "HYPOTHEQUE"
        elif type_produit == "CREDIT_BAIL":
            type_garantie = "GAGE"
        else:
            type_garantie = random.choice(TYPES_GARANTIE)
        
        # Valeur initiale de la garantie (entre 80% et 150% du montant résiduel)
        valeur_initiale = montant_residuel * random.uniform(0.8, 1.5)
        
        # Valeur actuelle (entre 70% et 130% de la valeur initiale)
        valeur_actuelle = valeur_initiale * random.uniform(0.7, 1.3)
        
        # Date d'évaluation
        date_evaluation = random_date(
            datetime(2023, 1, 1),
            datetime(2024, 12, 31)
        ).strftime("%Y-%m-%d")
        
        devise = exposition_row["DEVISE"]
        rang = random.randint(1, 3)
        taux_couverture = min(1.0, valeur_actuelle / montant_residuel)
        
        data.append({
            "GARANTIE_ID": generate_id("GAR", i),
            "EXPOSITION_ID": exposition_id,
            "TYPE_GARANTIE": type_garantie,
            "VALEUR_INITIALE": round(valeur_initiale, 2),
            "VALEUR_ACTUELLE": round(valeur_actuelle, 2),
            "DATE_EVALUATION": date_evaluation,
            "DEVISE": devise,
            "RANG": rang,
            "TAUX_COUVERTURE": round(taux_couverture, 2)
        })
    
    df = pd.DataFrame(data)
    filename = f"{OUTPUT_DIR}/CORE_GARANTIES_{DATE_REPORTING}.csv"
    df.to_csv(filename, index=False)
    logger.info(f"Fichier des garanties généré: {filename}")
    return df

def generate_notations(contreparties_df):
    """Génère le fichier des notations."""
    logger.info("Génération des notations...")
    
    data = []
    
    for _, contrepartie in contreparties_df.iterrows():
        contrepartie_id = contrepartie["CONTREPARTIE_ID"]
        type_contrepartie = contrepartie["TYPE_CONTREPARTIE"]
        
        # Type de notation selon le type de contrepartie
        if type_contrepartie in ["SOUVERAIN", "FINANCIER"]:
            type_notation = "EXTERNE"
        elif type_contrepartie == "CORPORATE" and contrepartie["SEGMENT"] in ["ETI", "GRANDE_ENTREPRISE"]:
            type_notation = random.choice(["INTERNE", "EXTERNE"])
        else:
            type_notation = "INTERNE"
        
        # Notation
        if type_notation == "INTERNE":
            notation = random.choice(NOTATIONS["INTERNE"])
            score = random.uniform(300, 850)
            source = "MODELE_INTERNE"
        else:
            notation = random.choice(NOTATIONS["EXTERNE"])
            score = None
            source = random.choice(SOURCES_NOTATION[1:])  # Exclure MODELE_INTERNE
        
        # Date de notation
        date_notation = random_date(
            datetime(2024, 6, 1),
            datetime(2024, 12, 31)
        ).strftime("%Y-%m-%d")
        
        # Notation précédente (légèrement différente)
        idx_actuelle = NOTATIONS[type_notation].index(notation)
        delta = random.choice([-2, -1, 0, 0, 0, 1])  # Plus de chances de rester stable
        idx_precedente = max(0, min(len(NOTATIONS[type_notation]) - 1, idx_actuelle + delta))
        notation_precedente = NOTATIONS[type_notation][idx_precedente]
        
        # Date de notation précédente
        date_notation_precedente = random_date(
            datetime(2023, 6, 1),
            datetime(2024, 5, 31)
        ).strftime("%Y-%m-%d")
        
        data.append({
            "CONTREPARTIE_ID": contrepartie_id,
            "TYPE_NOTATION": type_notation,
            "NOTATION": notation,
            "SCORE": score,
            "DATE_NOTATION": date_notation,
            "NOTATION_PRECEDENTE": notation_precedente,
            "DATE_NOTATION_PRECEDENTE": date_notation_precedente,
            "SOURCE": source
        })
    
    df = pd.DataFrame(data)
    filename = f"{OUTPUT_DIR}/MOODY_RATINGS_{DATE_REPORTING}.csv"
    df.to_csv(filename, index=False)
    logger.info(f"Fichier des notations généré: {filename}")
    return df

def generate_parametres_risque():
    """Génère le fichier des paramètres de risque."""
    logger.info("Génération des paramètres de risque...")
    
    data = []
    segment_id = 1
    
    # Combinaisons de segments
    for type_produit in TYPES_PRODUIT:
        for type_contrepartie in TYPES_CONTREPARTIE:
            # Filtrer les combinaisons non pertinentes
            if (type_contrepartie == "RETAIL" and type_produit in ["OBLIGATION_ENTREPRISE", "OBLIGATION_SOUVERAINE"]) or \
               (type_contrepartie == "SOUVERAIN" and type_produit in ["PRET_CONSOMMATION", "CARTE_CREDIT"]):
                continue
            
            # Pour chaque notation possible
            if type_contrepartie == "RETAIL":
                notations = ["SCORE_300_400", "SCORE_400_500", "SCORE_500_600", "SCORE_600_700", "SCORE_700_850"]
            else:
                notations = NOTATIONS["INTERNE"][:10]  # Prendre les 10 premières notations
            
            for notation in notations:
                # Pour chaque scénario
                for scenario in SCENARIOS:
                    # Paramètres de base selon le type de produit et la notation
                    if type_contrepartie == "RETAIL":
                        base_pd_12m = random.uniform(0.005, 0.05)
                    elif type_contrepartie == "CORPORATE":
                        if notation in ["AAA", "AA+", "AA"]:
                            base_pd_12m = random.uniform(0.0001, 0.001)
                        elif notation in ["AA-", "A+", "A", "A-"]:
                            base_pd_12m = random.uniform(0.001, 0.005)
                        else:
                            base_pd_12m = random.uniform(0.005, 0.02)
                    elif type_contrepartie == "SOUVERAIN":
                        base_pd_12m = random.uniform(0.0001, 0.005)
                    else:  # FINANCIER
                        base_pd_12m = random.uniform(0.001, 0.01)
                    
                    # D'abord, on calcule une PD lifetime de base
                    base_pd_lifetime = base_pd_12m * random.uniform(2, 5)

                    # Ensuite, on applique les ajustements de scénario aux deux PD
                    if scenario == "OPTIMISTE":
                        pd_12m = base_pd_12m * random.uniform(0.7, 0.9)
                        pd_lifetime = base_pd_lifetime * random.uniform(0.7, 0.9)
                    elif scenario == "PESSIMISTE":
                        pd_12m = base_pd_12m * random.uniform(1.1, 1.5)
                        pd_lifetime = base_pd_lifetime * random.uniform(1.1, 1.5)
                    else:  # BASE
                        pd_12m = base_pd_12m
                        pd_lifetime = base_pd_lifetime
                    
                    # PD lifetime (entre 2 et 5 fois la PD 12m)
                    pd_lifetime = pd_12m * random.uniform(2, 5)
                    
                    # LGD selon le type de produit
                    if type_produit == "PRET_IMMOBILIER":
                        lgd = random.uniform(0.1, 0.3)
                    elif type_produit in ["PRET_CONSOMMATION", "CARTE_CREDIT", "DECOUVERTS"]:
                        lgd = random.uniform(0.4, 0.8)
                    elif type_produit == "PRET_ENTREPRISE":
                        lgd = random.uniform(0.3, 0.6)
                    else:
                        lgd = random.uniform(0.2, 0.5)
                    
                    # CCF pour les produits hors bilan
                    if type_produit in ["FACILITE_CREDIT", "CARTE_CREDIT", "GARANTIE_FINANCIERE", "LETTRE_CREDIT"]:
                        ccf = random.uniform(0.2, 1.0)
                    else:
                        ccf = 1.0
                    
                    # ELBE pour les expositions en défaut (Stage 3)
                    elbe = lgd * random.uniform(0.8, 1.2)
                    
                    # Poids du scénario
                    poids_scenario = POIDS_SCENARIOS[scenario]
                    
                    data.append({
                        "SEGMENT_ID": generate_id("SEG", segment_id),
                        "TYPE_PRODUIT": type_produit,
                        "TYPE_CONTREPARTIE": type_contrepartie,
                        "NOTATION": notation,
                        "PD_12M": round(pd_12m, 6),
                        "PD_LIFETIME": round(pd_lifetime, 6),
                        "LGD": round(lgd, 4),
                        "CCF": round(ccf, 4),
                        "ELBE": round(elbe, 4),
                        "SCENARIO": scenario,
                        "POIDS_SCENARIO": poids_scenario
                    })
                    
                    segment_id += 1
    
    df = pd.DataFrame(data)
    filename = f"{OUTPUT_DIR}/SAS_PARAMETRES_{DATE_REPORTING}.csv"
    df.to_csv(filename, index=False)
    logger.info(f"Fichier des paramètres de risque généré: {filename}")
    return df

def generate_criteres_staging():
    """Génère le fichier des critères de staging."""
    logger.info("Génération des critères de staging...")
    
    data = []
    regle_id = 1
    
    # Règles générales pour tous les produits
    for type_produit in ["TOUS"]:
        for type_contrepartie in ["TOUS"]:
            # Règle pour les jours d'impayé > 90 jours (Stage 3)
            data.append({
                "REGLE_ID": generate_id("RULE", regle_id),
                "TYPE_PRODUIT": type_produit,
                "TYPE_CONTREPARTIE": type_contrepartie,
                "CRITERE": "JOURS_IMPAYE",
                "OPERATEUR": ">=",
                "VALEUR": "90",
                "STAGE_CIBLE": 3,
                "PRIORITE": 1000
            })
            regle_id += 1
            
            # Règle pour les jours d'impayé entre 30 et 89 jours (Stage 2)
            data.append({
                "REGLE_ID": generate_id("RULE", regle_id),
                "TYPE_PRODUIT": type_produit,
                "TYPE_CONTREPARTIE": type_contrepartie,
                "CRITERE": "JOURS_IMPAYE",
                "OPERATEUR": ">=",
                "VALEUR": "30",
                "STAGE_CIBLE": 2,
                "PRIORITE": 900
            })
            regle_id += 1
            
            # Règle pour les restructurations (Stage 2 ou 3 selon la perte)
            data.append({
                "REGLE_ID": generate_id("RULE", regle_id),
                "TYPE_PRODUIT": type_produit,
                "TYPE_CONTREPARTIE": type_contrepartie,
                "CRITERE": "FLAG_RESTRUCTURE",
                "OPERATEUR": "==",
                "VALEUR": "TRUE",
                "STAGE_CIBLE": 2,
                "PRIORITE": 800
            })
            regle_id += 1
            
            # Règle pour la watch list (Stage 2)
            data.append({
                "REGLE_ID": generate_id("RULE", regle_id),
                "TYPE_PRODUIT": type_produit,
                "TYPE_CONTREPARTIE": type_contrepartie,
                "CRITERE": "FLAG_WATCH_LIST",
                "OPERATEUR": "==",
                "VALEUR": "TRUE",
                "STAGE_CIBLE": 2,
                "PRIORITE": 700
            })
            regle_id += 1
    
    # Règles spécifiques par type de produit
    for type_produit in TYPES_PRODUIT:
        # Règles pour les prêts immobiliers
        if type_produit == "PRET_IMMOBILIER":
            data.append({
                "REGLE_ID": generate_id("RULE", regle_id),
                "TYPE_PRODUIT": type_produit,
                "TYPE_CONTREPARTIE": "RETAIL",
                "CRITERE": "LTV",
                "OPERATEUR": ">",
                "VALEUR": "0.9",
                "STAGE_CIBLE": 2,
                "PRIORITE": 600
            })
            regle_id += 1
        
        # Règles pour les prêts aux entreprises
        elif type_produit == "PRET_ENTREPRISE":
            data.append({
                "REGLE_ID": generate_id("RULE", regle_id),
                "TYPE_PRODUIT": type_produit,
                "TYPE_CONTREPARTIE": "CORPORATE",
                "CRITERE": "DEGRADATION_NOTATION",
                "OPERATEUR": ">=",
                "VALEUR": "2",
                "STAGE_CIBLE": 2,
                "PRIORITE": 600
            })
            regle_id += 1
    
    # Règles spécifiques par type de contrepartie
    for type_contrepartie in TYPES_CONTREPARTIE:
        if type_contrepartie == "CORPORATE":
            data.append({
                "REGLE_ID": generate_id("RULE", regle_id),
                "TYPE_PRODUIT": "TOUS",
                "TYPE_CONTREPARTIE": type_contrepartie,
                "CRITERE": "BREACH_COVENANT",
                "OPERATEUR": "==",
                "VALEUR": "TRUE",
                "STAGE_CIBLE": 2,
                "PRIORITE": 650
            })
            regle_id += 1
        
        elif type_contrepartie == "SOUVERAIN":
            data.append({
                "REGLE_ID": generate_id("RULE", regle_id),
                "TYPE_PRODUIT": "TOUS",
                "TYPE_CONTREPARTIE": type_contrepartie,
                "CRITERE": "DEGRADATION_NOTATION",
                "OPERATEUR": ">=",
                "VALEUR": "3",
                "STAGE_CIBLE": 2,
                "PRIORITE": 650
            })
            regle_id += 1
    
    df = pd.DataFrame(data)
    filename = f"{OUTPUT_DIR}/RISK_STAGING_{DATE_REPORTING}.csv"
    df.to_csv(filename, index=False)
    logger.info(f"Fichier des critères de staging généré: {filename}")
    return df

def generate_donnees_macro():
    """Génère le fichier des données macroéconomiques."""
    logger.info("Génération des données macroéconomiques...")
    
    data = []
    
    # Générer des données pour les 3 dernières années (par trimestre)
    start_date = datetime(2022, 1, 1)
    
    for i in range(12):  # 12 trimestres
        date = (start_date + timedelta(days=i*90)).strftime("%Y-%m-%d")
        
        for scenario in SCENARIOS:
            for pays in PAYS:
                # Valeurs de base
                if scenario == "BASE":
                    pib_croissance = random.uniform(0.01, 0.025)
                    chomage = random.uniform(0.06, 0.08)
                    inflation = random.uniform(0.015, 0.025)
                    taux_directeur = random.uniform(0.02, 0.03)
                    prix_immobilier_var = random.uniform(0.01, 0.03)
                    indice_boursier_var = random.uniform(0.02, 0.04)
                elif scenario == "OPTIMISTE":
                    pib_croissance = random.uniform(0.025, 0.04)
                    chomage = random.uniform(0.04, 0.06)
                    inflation = random.uniform(0.01, 0.02)
                    taux_directeur = random.uniform(0.015, 0.025)
                    prix_immobilier_var = random.uniform(0.03, 0.05)
                    indice_boursier_var = random.uniform(0.04, 0.07)
                else:  # PESSIMISTE
                    pib_croissance = random.uniform(-0.01, 0.01)
                    chomage = random.uniform(0.08, 0.12)
                    inflation = random.uniform(0.025, 0.04)
                    taux_directeur = random.uniform(0.03, 0.045)
                    prix_immobilier_var = random.uniform(-0.02, 0.01)
                    indice_boursier_var = random.uniform(-0.03, 0.01)
                
                # Ajustements par pays
                if pays in ["FR", "DE", "IT", "ES"]:  # Zone Euro
                    taux_directeur *= 0.9  # Taux BCE plus bas
                elif pays in ["GB", "US"]:  # UK/US
                    taux_directeur *= 1.1  # Taux plus élevés
                
                data.append({
                    "DATE": date,
                    "SCENARIO": scenario,
                    "PAYS": pays,
                    "PIB_CROISSANCE": round(pib_croissance, 4),
                    "CHOMAGE": round(chomage, 4),
                    "INFLATION": round(inflation, 4),
                    "TAUX_DIRECTEUR": round(taux_directeur, 4),
                    "PRIX_IMMOBILIER_VAR": round(prix_immobilier_var, 4),
                    "INDICE_BOURSIER_VAR": round(indice_boursier_var, 4)
                })
    
    df = pd.DataFrame(data)
    filename = f"{OUTPUT_DIR}/MARKET_MACRO_{DATE_REPORTING}.csv"
    df.to_csv(filename, index=False)
    logger.info(f"Fichier des données macroéconomiques généré: {filename}")
    return df

def generate_historique_defauts(expositions_df):
    """Génère le fichier historique des défauts."""
    logger.info("Génération de l'historique des défauts...")
    
    data = []
    
    # Sélectionner les expositions en Stage 3
    expositions_defaut = expositions_df[expositions_df["STAGE_ACTUEL"] == 3]
    
    for _, exposition in expositions_defaut.iterrows():
        exposition_id = exposition["EXPOSITION_ID"]
        contrepartie_id = exposition["CONTREPARTIE_ID"]
        montant_residuel = exposition["MONTANT_RESIDUEL"]
        
        # Date de défaut (entre 1 et 12 mois avant la date de reporting)
        date_defaut = (datetime.strptime(DATE_REPORTING, "%Y%m%d") - 
                      timedelta(days=random.randint(30, 365))).strftime("%Y-%m-%d")
        
        type_defaut = random.choice(TYPES_DEFAUT)
        
        # Montant recouvré (entre 0% et 70% du montant en défaut)
        montant_recouvre = montant_residuel * random.uniform(0, 0.7)
        
        statut_recouvrement = random.choice(STATUTS_RECOUVREMENT)
        
        # Durée du recouvrement
        if statut_recouvrement == "NON_DEMARRE":
            duree_recouvrement = 0
        elif statut_recouvrement == "EN_COURS":
            duree_recouvrement = random.randint(1, 180)
        elif statut_recouvrement == "TERMINE":
            duree_recouvrement = random.randint(30, 365)
        else:  # ABANDONNE
            duree_recouvrement = random.randint(180, 730)
        
        data.append({
            "CONTREPARTIE_ID": contrepartie_id,
            "EXPOSITION_ID": exposition_id,
            "DATE_DEFAUT": date_defaut,
            "TYPE_DEFAUT": type_defaut,
            "MONTANT_DEFAUT": round(montant_residuel, 2),
            "MONTANT_RECOUVRE": round(montant_recouvre, 2),
            "STATUT_RECOUVREMENT": statut_recouvrement,
            "DUREE_RECOUVREMENT": duree_recouvrement
        })
    
    df = pd.DataFrame(data)
    filename = f"{OUTPUT_DIR}/RISK_DEFAUTS_{DATE_REPORTING}.csv"
    df.to_csv(filename, index=False)
    logger.info(f"Fichier historique des défauts généré: {filename}")
    return df

def simulate_etl_process():
    """Simule le processus ETL complet."""
    logger.info("Démarrage de la simulation du processus ETL...")
    
    # Création du répertoire de sortie
    ensure_output_dir()
    
    # Génération des fichiers de données brutes
    contreparties_df = generate_contreparties()
    expositions_df = generate_expositions(contreparties_df)
    garanties_df = generate_garanties(expositions_df)
    notations_df = generate_notations(contreparties_df)
    parametres_df = generate_parametres_risque()
    criteres_df = generate_criteres_staging()
    macro_df = generate_donnees_macro()
    defauts_df = generate_historique_defauts(expositions_df)
    
    logger.info("Simulation du processus ETL terminée avec succès.")
    
    # Retourner les DataFrames pour utilisation ultérieure
    return {
        "contreparties": contreparties_df,
        "expositions": expositions_df,
        "garanties": garanties_df,
        "notations": notations_df,
        "parametres": parametres_df,
        "criteres": criteres_df,
        "macro": macro_df,
        "defauts": defauts_df
    }

def enrich_data(dataframes):
    """Enrichit les données pour le calcul ECL."""
    logger.info("Enrichissement des données pour le calcul ECL...")
    
    # Récupération des DataFrames
    expositions_df = dataframes["expositions"].copy()
    garanties_df = dataframes["garanties"].copy()
    notations_df = dataframes["notations"].copy()
    parametres_df = dataframes["parametres"].copy()
    
    # 1. Enrichissement des expositions avec les informations de garantie
    # Calculer la valeur totale des garanties par exposition
    garanties_par_exposition = garanties_df.groupby("EXPOSITION_ID").agg({
        "VALEUR_ACTUELLE": "sum",
        "TAUX_COUVERTURE": "mean"
    }).reset_index()
    
    # Fusionner avec les expositions
    expositions_enrichies = pd.merge(
        expositions_df,
        garanties_par_exposition,
        on="EXPOSITION_ID",
        how="left"
    )
    
    # Remplacer les NaN par 0 pour les expositions sans garantie
    expositions_enrichies["VALEUR_ACTUELLE"] = expositions_enrichies["VALEUR_ACTUELLE"].fillna(0)
    expositions_enrichies["TAUX_COUVERTURE"] = expositions_enrichies["TAUX_COUVERTURE"].fillna(0)
    
    # Calculer le LTV (Loan-to-Value) pour les expositions avec garantie
    expositions_enrichies["LTV"] = expositions_enrichies.apply(
        lambda row: row["MONTANT_RESIDUEL"] / row["VALEUR_ACTUELLE"] if row["VALEUR_ACTUELLE"] > 0 else None,
        axis=1
    )
    
    # 2. Enrichissement des expositions avec les notations
    # Préparer les notations par contrepartie
    notations_recentes = notations_df.sort_values("DATE_NOTATION", ascending=False).drop_duplicates("CONTREPARTIE_ID")
    
    # Fusionner avec les expositions
    expositions_enrichies = pd.merge(
        expositions_enrichies,
        notations_recentes[["CONTREPARTIE_ID", "TYPE_NOTATION", "NOTATION", "SCORE"]],
        on="CONTREPARTIE_ID",
        how="left"
    )
    
    # 3. Calculer la dégradation de notation
    # Créer un mapping des notations vers des valeurs numériques
    notation_mapping = {}
    for type_notation, notations_list in NOTATIONS.items():
        notation_mapping.update({notation: i for i, notation in enumerate(notations_list)})
    
    # Fusionner avec les notations précédentes
    expositions_enrichies = pd.merge(
        expositions_enrichies,
        notations_df[["CONTREPARTIE_ID", "NOTATION_PRECEDENTE"]],
        on="CONTREPARTIE_ID",
        how="left"
    )
    
    # Calculer la dégradation
    def calculer_degradation(row):
        if pd.isna(row["NOTATION"]) or pd.isna(row["NOTATION_PRECEDENTE"]):
            return None
        
        notation_actuelle = notation_mapping.get(row["NOTATION"])
        notation_precedente = notation_mapping.get(row["NOTATION_PRECEDENTE"])
        
        if notation_actuelle is None or notation_precedente is None:
            return None
        
        return notation_actuelle - notation_precedente
    
    expositions_enrichies["DEGRADATION_NOTATION"] = expositions_enrichies.apply(calculer_degradation, axis=1)
    
    # 4. Ajouter des indicateurs de risque supplémentaires
    # Breach de covenant (simulé aléatoirement pour les entreprises)
    expositions_enrichies["BREACH_COVENANT"] = expositions_enrichies.apply(
        lambda row: random.random() < 0.1 if row["TYPE_CONTREPARTIE"] == "CORPORATE" else False,
        axis=1
    )
    
    # 5. Sauvegarder les données enrichies
    filename = f"{OUTPUT_DIR}/ENRICHED_EXPOSITIONS_{DATE_REPORTING}.csv"
    expositions_enrichies.to_csv(filename, index=False)
    logger.info(f"Fichier des expositions enrichies généré: {filename}")
    
    return expositions_enrichies

def main(date_reporting=None):
    """Fonction principale."""
    global DATE_REPORTING
    
    # Mise à jour de la date de reporting si fournie
    if date_reporting:
        DATE_REPORTING = date_reporting
        logger.info(f"Date de reporting mise à jour : {DATE_REPORTING}")
    
    # Fixer la graine aléatoire pour la reproductibilité
    random.seed(SEED)
    np.random.seed(SEED)
    
    logger.info("Démarrage de la simulation ETL pour le projet ECL")
    
    try:
        # Simuler le processus ETL
        dataframes = simulate_etl_process()
        
        # Enrichir les données
        expositions_enrichies = enrich_data(dataframes)
        
        logger.info("Simulation ETL terminée avec succès")
        
        # Retourner les DataFrames pour utilisation par d'autres modules
        return {
            "contreparties": dataframes["contreparties"],
            "expositions": dataframes["expositions"],
            "garanties": dataframes["garanties"],
            "notations": dataframes["notations"],
            "parametres": dataframes["parametres"],
            "criteres": dataframes["criteres"],
            "macro": dataframes["macro"],
            "defauts": dataframes["defauts"],
            "expositions_enrichies": expositions_enrichies
        }
        
    except Exception as e:
        logger.error(f"Erreur lors de la simulation ETL: {str(e)}")
        raise

if __name__ == "__main__":
    main()
