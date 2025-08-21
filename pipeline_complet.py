#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Pipeline complet ECL - Simulation ETL + Staging Engine
=====================================================

Ce script orchestre l'ensemble du pipeline :
1. Génération des données synthétiques (ETL Simulation)
2. Application des règles de staging (Staging Engine)
3. Génération du rapport final avec statistiques

Usage:
    python pipeline_complet.py [--date YYYYMMDD] [--verbose]
"""

import os
import sys
import pandas as pd
import numpy as np
import logging
from datetime import datetime
import argparse
import shutil
import glob

# Import des modules locaux
from etl_simulation import main as etl_main
from staging_engine import StagingEngine
from ecl_calculator import ECLCalculator

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("pipeline_complet.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("Pipeline_Complet")


class PipelineComplet:
    """
    Classe principale pour orchestrer le pipeline complet ECL.
    """
    
    def __init__(self, date_reference=None):
        """
        Initialise le pipeline complet.
        
        Args:
            date_reference (str, optional): Date de référence au format YYYYMMDD.
                Si None, utilise la date du jour.
        """
        self.date_reference = date_reference or datetime.now().strftime('%Y%m%d')
        self.dataframes_etl = None
        self.expositions_staged = None
        self.expositions_avec_ecl = None
        
        logger.info(f"Initialisation du pipeline complet pour la date {self.date_reference}")
    
    def archiver_anciens_fichiers(self):
        """
        Archive les anciens fichiers dans le dossier archive avant la nouvelle exécution.
        
        Returns:
            bool: True si l'archivage a réussi, False sinon.
        """
        try:
            logger.info("=" * 60)
            logger.info("ÉTAPE 0 : ARCHIVAGE DES ANCIENS FICHIERS")
            logger.info("=" * 60)
            
            # Créer le dossier archive s'il n'existe pas
            archive_dir = "archive"
            if not os.path.exists(archive_dir):
                os.makedirs(archive_dir)
                logger.info(f"Création du dossier d'archive : {archive_dir}")
            
            # Créer un sous-dossier avec timestamp pour cette archive
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            archive_subdir = os.path.join(archive_dir, f"archive_{timestamp}")
            os.makedirs(archive_subdir, exist_ok=True)
            
            fichiers_archives = 0
            
            # Dossiers à archiver
            dossiers_a_archiver = ['data', 'results']
            
            for dossier in dossiers_a_archiver:
                if os.path.exists(dossier):
                    # Créer le sous-dossier correspondant dans l'archive
                    archive_dossier = os.path.join(archive_subdir, dossier)
                    os.makedirs(archive_dossier, exist_ok=True)
                    
                    # Lister tous les fichiers CSV et TXT dans le dossier
                    patterns = ['*.csv', '*.txt', '*.log']
                    for pattern in patterns:
                        fichiers = glob.glob(os.path.join(dossier, pattern))
                        for fichier in fichiers:
                            try:
                                # Nom du fichier de destination
                                nom_fichier = os.path.basename(fichier)
                                destination = os.path.join(archive_dossier, nom_fichier)
                                
                                # Copier le fichier vers l'archive
                                shutil.copy2(fichier, destination)
                                fichiers_archives += 1
                                logger.info(f"Archivé : {fichier} → {destination}")
                                
                            except Exception as e:
                                logger.warning(f"Impossible d'archiver {fichier} : {str(e)}")
            
            # Archiver aussi les logs principaux
            logs_principaux = ['pipeline_complet.log', 'etl_simulation.log', 'ecl_calculator.log']
            for log_file in logs_principaux:
                if os.path.exists(log_file):
                    try:
                        destination = os.path.join(archive_subdir, log_file)
                        shutil.copy2(log_file, destination)
                        fichiers_archives += 1
                        logger.info(f"Archivé : {log_file} → {destination}")
                    except Exception as e:
                        logger.warning(f"Impossible d'archiver {log_file} : {str(e)}")
            
            if fichiers_archives > 0:
                logger.info(f"✅ Archivage terminé : {fichiers_archives} fichiers archivés dans {archive_subdir}")
                
                # Nettoyer les anciens fichiers (optionnel)
                self.nettoyer_anciens_fichiers()
                
            else:
                logger.info("ℹ️ Aucun fichier à archiver (première exécution)")
            
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de l'archivage : {str(e)}")
            return False
    
    def nettoyer_anciens_fichiers(self):
        """
        Nettoie les anciens fichiers des dossiers data et results après archivage.
        """
        try:
            logger.info("🧹 Nettoyage des anciens fichiers...")
            
            fichiers_supprimes = 0
            dossiers_a_nettoyer = ['data', 'results']
            
            for dossier in dossiers_a_nettoyer:
                if os.path.exists(dossier):
                    # Patterns de fichiers à supprimer
                    patterns = ['*.csv', '*.txt']
                    for pattern in patterns:
                        fichiers = glob.glob(os.path.join(dossier, pattern))
                        for fichier in fichiers:
                            try:
                                os.remove(fichier)
                                fichiers_supprimes += 1
                                logger.info(f"Supprimé : {fichier}")
                            except Exception as e:
                                logger.warning(f"Impossible de supprimer {fichier} : {str(e)}")
            
            logger.info(f"✅ Nettoyage terminé : {fichiers_supprimes} fichiers supprimés")
            
        except Exception as e:
            logger.warning(f"Erreur lors du nettoyage : {str(e)}")
    
    def lister_archives(self):
        """
        Liste les archives disponibles.
        """
        try:
            archive_dir = "archive"
            if os.path.exists(archive_dir):
                archives = [d for d in os.listdir(archive_dir) if d.startswith('archive_')]
                archives.sort(reverse=True)  # Plus récentes en premier
                
                logger.info("📁 ARCHIVES DISPONIBLES")
                logger.info("-" * 40)
                for archive in archives[:10]:  # Limiter à 10 plus récentes
                    archive_path = os.path.join(archive_dir, archive)
                    if os.path.isdir(archive_path):
                        # Extraire la date/heure de l'archive
                        date_archive = archive.replace('archive_', '')
                        date_formatee = datetime.strptime(date_archive, '%Y%m%d_%H%M%S').strftime('%Y-%m-%d %H:%M:%S')
                        
                        # Compter les fichiers dans l'archive
                        nb_fichiers = sum([len(files) for r, d, files in os.walk(archive_path)])
                        
                        logger.info(f"  {date_formatee} : {nb_fichiers} fichiers")
                
                if len(archives) > 10:
                    logger.info(f"  ... et {len(archives) - 10} autres archives")
            else:
                logger.info("📁 Aucune archive trouvée")
                
        except Exception as e:
            logger.warning(f"Erreur lors du listage des archives : {str(e)}")

    def executer_simulation_etl(self):
        """
        Exécute la simulation ETL pour générer les données synthétiques.
        
        Returns:
            bool: True si la simulation a réussi, False sinon.
        """
        try:
            logger.info("=" * 60)
            logger.info("ÉTAPE 1 : SIMULATION ETL")
            logger.info("=" * 60)
            
            # Exécution de la simulation ETL avec la date de référence
            self.dataframes_etl = etl_main(self.date_reference)
            
            if self.dataframes_etl is None:
                logger.error("La simulation ETL a échoué")
                return False
            
            logger.info("Simulation ETL terminée avec succès")
            
            # Affichage des statistiques
            self.afficher_statistiques_etl()
            
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de la simulation ETL : {str(e)}")
            return False
    
    def executer_staging_engine(self):
        """
        Exécute le moteur de staging pour appliquer les règles.
        
        Returns:
            bool: True si le staging a réussi, False sinon.
        """
        try:
            logger.info("=" * 60)
            logger.info("ÉTAPE 2 : STAGING ENGINE")
            logger.info("=" * 60)
            
            # Création du moteur de staging
            staging_engine = StagingEngine(self.date_reference)
            
            # Exécution du pipeline de staging
            success = staging_engine.executer_pipeline_complet()
            
            if not success:
                logger.error("Le staging engine a échoué")
                return False
            
            # Récupération des données stagées
            self.expositions_staged = staging_engine.expositions_staged
            
            logger.info("Staging engine terminé avec succès")
            
            # Affichage des statistiques de staging
            self.afficher_statistiques_staging()
            
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors du staging : {str(e)}")
            return False
    
    def executer_calcul_ecl(self):
        """
        Exécute le calcul ECL pour générer les fichiers CSV détaillés.
        
        Returns:
            bool: True si le calcul a réussi, False sinon.
        """
        try:
            logger.info("=" * 60)
            logger.info("ÉTAPE 3 : CALCUL ECL")
            logger.info("=" * 60)
            
            # Création du calculateur ECL
            ecl_calculator = ECLCalculator(self.date_reference)
            
            # Exécution du calcul ECL complet
            success = ecl_calculator.run()
            
            if not success:
                logger.error("Le calcul ECL a échoué")
                return False
            
            logger.info("Calcul ECL terminé avec succès")
            
            # Affichage des statistiques ECL
            self.afficher_statistiques_ecl()
            
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors du calcul ECL : {str(e)}")
            return False
    
    def afficher_statistiques_etl(self):
        """
        Affiche les statistiques des données générées par l'ETL.
        """
        logger.info("\n📊 STATISTIQUES ETL")
        logger.info("-" * 40)
        
        if self.dataframes_etl:
            for nom, df in self.dataframes_etl.items():
                if df is not None:
                    logger.info(f"{nom:20} : {len(df):,} lignes")
            
            # Statistiques détaillées sur les expositions
            expositions = self.dataframes_etl.get('expositions_enrichies')
            if expositions is not None:
                logger.info("\n📈 RÉPARTITION DES EXPOSITIONS")
                logger.info("-" * 40)
                
                # Par type de contrepartie
                type_stats = expositions['TYPE_CONTREPARTIE'].value_counts()
                for type_cp, count in type_stats.items():
                    pct = (count / len(expositions)) * 100
                    logger.info(f"  {type_cp:12} : {count:,} ({pct:.1f}%)")
                
                # Par stage initial
                if 'STAGE_ACTUEL' in expositions.columns:
                    logger.info("\n🎯 RÉPARTITION DES STAGES INITIAUX")
                    logger.info("-" * 40)
                    stage_stats = expositions['STAGE_ACTUEL'].value_counts().sort_index()
                    for stage, count in stage_stats.items():
                        pct = (count / len(expositions)) * 100
                        logger.info(f"  Stage {stage:1} : {count:,} ({pct:.1f}%)")
                
                # Montants totaux
                if 'MONTANT_RESIDUEL' in expositions.columns:
                    montant_total = expositions['MONTANT_RESIDUEL'].sum()
                    logger.info(f"\n💰 MONTANT TOTAL : {montant_total:,.2f} €")
    
    def afficher_statistiques_staging(self):
        """
        Affiche les statistiques après application des règles de staging.
        """
        logger.info("\n🔄 STATISTIQUES STAGING")
        logger.info("-" * 40)
        
        if self.expositions_staged is not None:
            # Comparaison avant/après staging
            if 'STAGE_ACTUEL' in self.expositions_staged.columns and 'STAGE_FINAL' in self.expositions_staged.columns:
                logger.info("📊 COMPARAISON AVANT/APRÈS STAGING")
                logger.info("-" * 40)
                
                stage_initial = self.expositions_staged['STAGE_ACTUEL'].value_counts().sort_index()
                stage_final = self.expositions_staged['STAGE_FINAL'].value_counts().sort_index()
                
                for stage in [1, 2, 3]:
                    initial = stage_initial.get(stage, 0)
                    final = stage_final.get(stage, 0)
                    evolution = final - initial
                    signe = "+" if evolution > 0 else ""
                    logger.info(f"  Stage {stage} : {initial:,} → {final:,} ({signe}{evolution:,})")
                
                # Calcul des migrations
                migrations = self.expositions_staged[
                    self.expositions_staged['STAGE_ACTUEL'] != self.expositions_staged['STAGE_FINAL']
                ]
                
                if len(migrations) > 0:
                    logger.info(f"\n🔄 MIGRATIONS : {len(migrations):,} expositions ont changé de stage")
                    
                    # Détail des migrations
                    migration_stats = migrations.groupby(['STAGE_ACTUEL', 'STAGE_FINAL']).size()
                    for (stage_from, stage_to), count in migration_stats.items():
                        logger.info(f"  Stage {stage_from} → Stage {stage_to} : {count:,}")
    
    def afficher_statistiques_ecl(self):
        """
        Affiche les statistiques des calculs ECL.
        """
        try:
            # Charger le fichier de synthèse ECL s'il existe
            synthese_file = f"results/ECL_PAR_SEGMENT_{self.date_reference}.csv"
            if os.path.exists(synthese_file):
                segment_ecl = pd.read_csv(synthese_file)
                
                logger.info("\n💰 STATISTIQUES ECL")
                logger.info("-" * 40)
                
                # Totaux
                total_exposition = segment_ecl['EXPOSITION_NETTE'].sum()
                total_ecl = segment_ecl['ECL_TOTAL'].sum()
                taux_global = total_ecl / total_exposition if total_exposition > 0 else 0
                
                logger.info(f"Exposition totale    : {total_exposition:,.2f} €")
                logger.info(f"ECL total           : {total_ecl:,.2f} €")
                logger.info(f"Taux de provision   : {taux_global:.4%}")
                
                # Top 5 des segments par ECL
                top_segments = segment_ecl.nlargest(5, 'ECL_TOTAL')
                logger.info("\n🏆 TOP 5 SEGMENTS PAR ECL")
                logger.info("-" * 40)
                for _, segment in top_segments.iterrows():
                    produit = segment.get('TYPE_PRODUIT', 'N/A')
                    ecl = segment['ECL_TOTAL']
                    concentration = segment.get('CONCENTRATION_ECL', 0) * 100
                    logger.info(f"  {produit:15} : {ecl:,.2f} € ({concentration:.1f}%)")
        
        except Exception as e:
            logger.warning(f"Impossible d'afficher les statistiques ECL : {str(e)}")

    def generer_rapport_final(self):
        """
        Génère un rapport final avec toutes les statistiques.
        
        Returns:
            bool: True si la génération a réussi, False sinon.
        """
        try:
            logger.info("=" * 60)
            logger.info("ÉTAPE 4 : GÉNÉRATION DU RAPPORT FINAL")
            logger.info("=" * 60)
            
            rapport_filename = f"data/RAPPORT_FINAL_{self.date_reference}.txt"
            
            with open(rapport_filename, 'w', encoding='utf-8') as f:
                f.write("RAPPORT FINAL - PIPELINE ECL\n")
                f.write("=" * 50 + "\n\n")
                f.write(f"Date de traitement : {self.date_reference}\n")
                f.write(f"Date de génération : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                
                if self.dataframes_etl:
                    f.write("1. DONNÉES GÉNÉRÉES PAR L'ETL\n")
                    f.write("-" * 30 + "\n")
                    for nom, df in self.dataframes_etl.items():
                        if df is not None:
                            f.write(f"{nom:25} : {len(df):,} lignes\n")
                    f.write("\n")
                
                if self.expositions_staged is not None:
                    f.write("2. RÉSULTATS DU STAGING\n")
                    f.write("-" * 30 + "\n")
                    
                    # Statistiques finales
                    stage_final = self.expositions_staged['STAGE_FINAL'].value_counts().sort_index()
                    for stage, count in stage_final.items():
                        pct = (count / len(self.expositions_staged)) * 100
                        f.write(f"Stage {stage} : {count:,} ({pct:.1f}%)\n")
                    
                    f.write("\n")
                    
                    # Montants par stage
                    if 'MONTANT_RESIDUEL' in self.expositions_staged.columns:
                        f.write("3. MONTANTS PAR STAGE FINAL\n")
                        f.write("-" * 30 + "\n")
                        
                        montants_stage = self.expositions_staged.groupby('STAGE_FINAL')['MONTANT_RESIDUEL'].sum()
                        montant_total = self.expositions_staged['MONTANT_RESIDUEL'].sum()
                        
                        for stage, montant in montants_stage.items():
                            pct = (montant / montant_total) * 100
                            f.write(f"Stage {stage} : {montant:,.2f} € ({pct:.1f}%)\n")
                        
                        f.write(f"\nMontant total : {montant_total:,.2f} €\n")
                
                # Ajout des statistiques ECL
                if self.expositions_avec_ecl is not None:
                    f.write("\n4. CALCULS ECL\n")
                    f.write("-" * 30 + "\n")
                    
                    ecl_total = self.expositions_avec_ecl['ECL_TOTAL'].sum()
                    ead_total = self.expositions_avec_ecl['EAD'].sum()
                    taux_ecl_global = (ecl_total / ead_total) * 100 if ead_total > 0 else 0
                    
                    f.write(f"ECL total : {ecl_total:,.2f} €\n")
                    f.write(f"EAD total : {ead_total:,.2f} €\n")
                    f.write(f"Taux ECL global : {taux_ecl_global:.3f}%\n\n")
                    
                    # ECL par stage
                    f.write("ECL par stage final :\n")
                    ecl_par_stage = self.expositions_avec_ecl.groupby('STAGE_FINAL')['ECL_TOTAL'].sum()
                    for stage, ecl_stage in ecl_par_stage.items():
                        pct = (ecl_stage / ecl_total) * 100 if ecl_total > 0 else 0
                        f.write(f"  Stage {stage} : {ecl_stage:,.2f} € ({pct:.1f}%)\n")
                    
                    f.write("\n")
                    
                    # Contribution par scénario
                    f.write("Contribution par scénario :\n")
                    ecl_base = self.expositions_avec_ecl['ECL_BASE'].sum() * 0.6
                    ecl_optimiste = self.expositions_avec_ecl['ECL_OPTIMISTE'].sum() * 0.2
                    ecl_pessimiste = self.expositions_avec_ecl['ECL_PESSIMISTE'].sum() * 0.2
                    
                    f.write(f"  Base (60%) : {ecl_base:,.2f} €\n")
                    f.write(f"  Optimiste (20%) : {ecl_optimiste:,.2f} €\n")
                    f.write(f"  Pessimiste (20%) : {ecl_pessimiste:,.2f} €\n")
            
            logger.info(f"Rapport final généré : {rapport_filename}")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de la génération du rapport : {str(e)}")
            return False
    
    def executer_pipeline_complet(self):
        """
        Exécute le pipeline complet : ETL + Staging + Rapport.
        
        Returns:
            bool: True si tout a réussi, False sinon.
        """
        logger.info("🚀 DÉMARRAGE DU PIPELINE COMPLET ECL")
        logger.info("=" * 60)
        
        start_time = datetime.now()
        
        try:
            # Étape 0 : Archivage des anciens fichiers
            self.archiver_anciens_fichiers()
            
            # Étape 1 : Simulation ETL
            if not self.executer_simulation_etl():
                return False
            
            # Étape 2 : Staging Engine
            if not self.executer_staging_engine():
                return False
            
            # Étape 3 : Calcul ECL
            if not self.executer_calcul_ecl():
                return False
            
            # Étape 4 : Rapport final
            if not self.generer_rapport_final():
                return False
            
            # Calcul du temps d'exécution
            end_time = datetime.now()
            duree = end_time - start_time
            
            logger.info("=" * 60)
            logger.info("✅ PIPELINE COMPLET TERMINÉ AVEC SUCCÈS")
            logger.info("=" * 60)
            logger.info(f"Durée totale d'exécution : {duree}")
            logger.info(f"Fichiers générés dans le dossier : data/")
            logger.info("📋 FICHIERS PRINCIPAUX :")
            logger.info("  - EXPOSITIONS_STAGED_*.csv (avec stages finaux)")
            logger.info("  - ECL_CALCULS_DETAILLES_*.csv (avec tous les calculs ECL)")
            logger.info("  - RAPPORT_FINAL_*.txt (rapport de synthèse)")
            logger.info("  - RAPPORT_ECL_*.txt (rapport détaillé ECL)")
            
            return True
            
        except Exception as e:
            logger.error(f"Erreur critique dans le pipeline : {str(e)}")
            return False


def main():
    """
    Point d'entrée principal du pipeline complet.
    """
    # Parsing des arguments
    parser = argparse.ArgumentParser(
        description='Pipeline complet ECL - Simulation ETL + Staging Engine',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples d'utilisation :
    python pipeline_complet.py
    python pipeline_complet.py --date 20250101
    python pipeline_complet.py --date 20250101 --verbose
        """
    )
    
    parser.add_argument(
        '--date', 
        type=str, 
        help='Date de référence au format YYYYMMDD (défaut: date du jour)'
    )
    parser.add_argument(
        '--verbose', 
        action='store_true', 
        help='Active le mode verbeux avec plus de détails'
    )
    parser.add_argument(
        '--list-archives', 
        action='store_true', 
        help='Liste les archives disponibles et quitte'
    )
    
    args = parser.parse_args()
    
    # Configuration du niveau de log
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Création du pipeline
    pipeline = PipelineComplet(args.date)
    
    # Si demande de listage des archives
    if args.list_archives:
        pipeline.lister_archives()
        return 0
    
    # Exécution du pipeline complet
    success = pipeline.executer_pipeline_complet()
    
    # Code de retour
    return 0 if success else 1


if __name__ == '__main__':
    sys.exit(main())
