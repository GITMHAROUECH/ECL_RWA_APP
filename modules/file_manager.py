import os
import shutil
import glob
from datetime import datetime
import logging
import streamlit as st

logger = logging.getLogger(__name__)

def archiver_resultats():
    """
    Archive les fichiers existants des dossiers 'data' et 'results'
    dans un sous-dossier horodaté du répertoire 'archive'.
    """
    archive_dir = "archive"
    if not os.path.exists(archive_dir):
        os.makedirs(archive_dir)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    archive_subdir = os.path.join(archive_dir, f"execution_{timestamp}")
    os.makedirs(archive_subdir, exist_ok=True)

    fichiers_archives = 0
    dossiers_a_archiver = ['data', 'results']

    for dossier in dossiers_a_archiver:
        if os.path.exists(dossier):
            destination_dossier = os.path.join(archive_subdir, dossier)
            os.makedirs(destination_dossier, exist_ok=True)
            
            fichiers = glob.glob(os.path.join(dossier, '*.csv'))
            for fichier in fichiers:
                try:
                    shutil.copy(fichier, destination_dossier)
                    fichiers_archives += 1
                except Exception as e:
                    logger.warning(f"Impossible d'archiver {fichier}: {e}")
    
    if fichiers_archives > 0:
        logger.info(f"{fichiers_archives} fichiers ont été archivés dans {archive_subdir}")
        st.toast(f"📁 {fichiers_archives} anciens résultats archivés.")
    
    return True