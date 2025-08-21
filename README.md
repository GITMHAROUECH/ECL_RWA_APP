# ECL IFRS 9 - Calculateur Pédagogique

## 🎯 Vue d'ensemble

Cette application web interactive permet de comprendre et d'explorer le processus de calcul des pertes de crédit attendues (ECL) selon la norme IFRS 9. Développée avec Streamlit, elle offre une interface pédagogique en 4 étapes pour démontrer le pipeline complet de calcul ECL.

## ✨ Fonctionnalités principales

### 🎛️ Étape 1 : Simulation ETL
- Génération de données bancaires synthétiques réalistes
- Configuration personnalisable (nombre de contreparties, expositions, etc.)
- Simulation de 9 tables de données interconnectées
- Visualisations de la qualité et distribution des données

### 🔄 Étape 2 : Staging IFRS 9
- Application automatique des règles de staging
- Classification en 3 stages selon le risque de crédit
- Visualisation des migrations entre stages
- Tableau interactif des règles de staging

### 📊 Étape 3 : Calcul ECL
- Calcul multi-scénarios (central, optimiste, pessimiste)
- Configuration des paramètres de risque (PD, LGD, EAD)
- Visualisations avancées (waterfall, sensibilité)
- Export des résultats détaillés

### 📈 Étape 4 : Reporting
- Synthèse exécutive avec métriques clés
- Contrôles qualité automatisés
- Export complet en ZIP
- Génération de rapports PDF

## 🚀 Installation et démarrage

### Prérequis
- Python 3.11+
- pip

### Installation
```bash
# Cloner le repository
git clone <repository-url>
cd ecl_web_app

# Installer les dépendances
pip install -r requirements.txt

# Lancer l'application
streamlit run app.py
```

L'application sera accessible à l'adresse : http://localhost:8501

## 📁 Structure du projet

```
ecl_web_app/
├── app.py                      # Application principale Streamlit
├── requirements.txt            # Dépendances Python
├── README.md                   # Documentation principale
├── modules/                    # Modules de l'application
│   ├── data_manager.py         # Gestionnaire de données
│   ├── etl_module.py          # Module ETL Streamlit
│   ├── staging_module.py      # Module staging Streamlit
│   ├── ecl_module.py          # Module calcul ECL
│   └── reporting_module.py    # Module reporting
├── data/                      # Données générées (CSV)
├── results/                   # Résultats de calculs
├── static/                    # Fichiers statiques
└── config/                    # Fichiers de configuration
```

## 🔧 Modules Python originaux

L'application intègre et adapte les modules Python suivants :

- `etl_simulation.py` : Simulation d'ETL bancaire
- `staging_engine.py` : Moteur de staging IFRS 9
- `ecl_calculator.py` : Calculateur ECL avec export
- `pipeline_complet.py` : Orchestration complète

## 📊 Architecture technique

### Backend
- **Streamlit** : Framework web principal
- **Pandas** : Manipulation de données
- **NumPy** : Calculs numériques
- **Plotly** : Visualisations interactives

### Stockage
- **CSV** : Backend de données pour le MVP
- **Architecture évolutive** : Préparé pour PostgreSQL

### Déploiement
- Compatible Streamlit Cloud, Vercel, Render
- Configuration Docker disponible
- CI/CD avec GitHub Actions

## 🎓 Aspects pédagogiques

### Contenu éducatif
- Explications détaillées de chaque étape IFRS 9
- Exemples concrets et cas d'usage
- Visualisations interactives pour la compréhension
- Glossaire des termes techniques

### Interactivité
- Configuration en temps réel des paramètres
- Visualisation immédiate des impacts
- Export des résultats pour analyse
- Navigation intuitive entre les étapes

## 🔒 Conformité et sécurité

### Données synthétiques
- Aucune donnée sensible ou réelle
- Génération aléatoire contrôlée
- Respect des patterns bancaires réalistes

### Validation
- Contrôles qualité automatisés
- Vérification de cohérence des données
- Traçabilité complète des calculs

## 📈 Métriques et KPIs

L'application calcule et affiche automatiquement :

- **Exposition totale** : Montant global du portefeuille
- **ECL total** : Pertes de crédit attendues
- **Taux de provision** : ECL / Exposition
- **Distribution par stage** : Répartition 1/2/3
- **Migrations** : Mouvements entre stages
- **Concentration** : Analyse par segments

## 🛠️ Configuration avancée

### Paramètres ETL
- Nombre de contreparties : 100-5000
- Nombre d'expositions : 500-10000
- Graine aléatoire : Reproductibilité
- Date de reporting : Personnalisable

### Paramètres ECL
- Pondérations de scénarios
- Facteurs de risque par stage
- LGD et taux de recouvrement
- Horizons temporels

## 📋 Guide d'utilisation

### Démarrage rapide
1. Lancer l'application
2. Étape 1 : Générer des données avec les paramètres par défaut
3. Étape 2 : Appliquer les règles de staging
4. Étape 3 : Calculer les ECL
5. Étape 4 : Consulter le rapport final

### Utilisation avancée
- Modifier les paramètres pour explorer différents scénarios
- Exporter les données à chaque étape
- Comparer les résultats avec différentes configurations
- Utiliser les visualisations pour l'analyse

## 🔄 Évolutions futures

### Version 2.0
- [ ] Base de données PostgreSQL
- [ ] Authentification utilisateur
- [ ] Historique des calculs
- [ ] API REST

### Version 3.0
- [ ] Machine Learning pour PD/LGD
- [ ] Stress testing automatisé
- [ ] Intégration temps réel
- [ ] Dashboard avancé

## 🤝 Contribution

Les contributions sont les bienvenues ! Merci de :

1. Fork le projet
2. Créer une branche feature
3. Commiter les changements
4. Pousser vers la branche
5. Ouvrir une Pull Request

## 📞 Support

Pour toute question ou problème :

- **Issues GitHub** : Problèmes techniques
- **Discussions** : Questions générales
- **Email** : support@manus.ai

## 📄 Licence

Ce projet est sous licence MIT. Voir le fichier `LICENSE` pour plus de détails.

## 🙏 Remerciements

- **Équipe Manus AI** : Développement et conception
- **Communauté IFRS 9** : Expertise métier
- **Streamlit** : Framework web excellent
- **Plotly** : Visualisations de qualité

---

**Version** : 1.0.0  
**Dernière mise à jour** : Juillet 2025  
**Développé par** : Manus AI

