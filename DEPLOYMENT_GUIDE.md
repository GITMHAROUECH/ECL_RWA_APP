# Guide de déploiement - ECL IFRS 9 Calculator

## 🚀 Options de déploiement

### 1. Streamlit Cloud (Recommandé)

**Avantages :**
- Déploiement gratuit et simple
- Intégration GitHub native
- SSL automatique
- Scaling automatique

**Étapes :**
1. Pousser le code sur GitHub
2. Se connecter à [share.streamlit.io](https://share.streamlit.io)
3. Connecter le repository GitHub
4. Sélectionner la branche `main`
5. Spécifier `app.py` comme fichier principal
6. Déployer

**Configuration requise :**
```toml
# .streamlit/config.toml
[server]
port = 8501
enableCORS = false
```

### 2. Heroku

**Étapes :**
1. Créer un compte Heroku
2. Installer Heroku CLI
3. Créer l'application :
```bash
heroku create ecl-ifrs9-calculator
```

4. Créer le fichier `Procfile` :
```
web: streamlit run app.py --server.port=$PORT --server.address=0.0.0.0
```

5. Déployer :
```bash
git push heroku main
```

### 3. Render

**Avantages :**
- Déploiement gratuit
- Build automatique depuis GitHub
- SSL inclus

**Configuration :**
- **Build Command :** `pip install -r requirements.txt`
- **Start Command :** `streamlit run app.py --server.port=$PORT --server.address=0.0.0.0`

### 4. Docker (Auto-hébergement)

**Étapes :**
1. Build de l'image :
```bash
docker build -t ecl-ifrs9 .
```

2. Lancement du container :
```bash
docker run -p 8501:8501 ecl-ifrs9
```

3. Avec docker-compose :
```bash
docker-compose up -d
```

### 5. AWS/GCP/Azure

**AWS Elastic Beanstalk :**
```bash
eb init
eb create ecl-ifrs9-env
eb deploy
```

**Google Cloud Run :**
```bash
gcloud run deploy ecl-ifrs9 --source .
```

## 📋 Checklist pré-déploiement

### Code
- [ ] Tests unitaires passent
- [ ] Pas de données sensibles dans le code
- [ ] Variables d'environnement configurées
- [ ] Requirements.txt à jour
- [ ] .gitignore configuré

### Configuration
- [ ] Config Streamlit optimisée
- [ ] Gestion des erreurs robuste
- [ ] Logs configurés
- [ ] Monitoring en place

### Sécurité
- [ ] Pas de secrets dans le code
- [ ] HTTPS activé
- [ ] Headers de sécurité
- [ ] Validation des entrées

### Performance
- [ ] Cache Streamlit activé
- [ ] Optimisation des DataFrames
- [ ] Compression des assets
- [ ] CDN si nécessaire

## 🔧 Variables d'environnement

```bash
# Optionnel - pour base de données future
DATABASE_URL=postgresql://user:pass@host:port/db
REDIS_URL=redis://host:port

# Configuration app
DEBUG=false
LOG_LEVEL=INFO
```

## 📊 Monitoring et logs

### Streamlit Cloud
- Logs automatiques dans l'interface
- Métriques d'usage disponibles

### Heroku
```bash
heroku logs --tail
```

### Docker
```bash
docker logs -f container_name
```

## 🔄 CI/CD avec GitHub Actions

Créer `.github/workflows/deploy.yml` :

```yaml
name: Deploy to Streamlit Cloud

on:
  push:
    branches: [ main ]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.11
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
    
    - name: Run tests
      run: |
        python -m pytest tests/
    
    - name: Deploy to Streamlit Cloud
      # Auto-deploy via GitHub integration
      run: echo "Deployed via Streamlit Cloud"
```

## 🛡️ Sécurité

### Headers de sécurité
```python
# Dans app.py
st.set_page_config(
    page_title="ECL IFRS 9 Calculator",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Headers de sécurité via reverse proxy
# X-Frame-Options: DENY
# X-Content-Type-Options: nosniff
# X-XSS-Protection: 1; mode=block
```

### Validation des entrées
```python
# Validation robuste des paramètres utilisateur
def validate_input(value, min_val, max_val):
    if not isinstance(value, (int, float)):
        raise ValueError("Valeur numérique requise")
    if value < min_val or value > max_val:
        raise ValueError(f"Valeur doit être entre {min_val} et {max_val}")
    return value
```

## 📈 Optimisation des performances

### Cache Streamlit
```python
@st.cache_data
def load_data():
    # Mise en cache des données lourdes
    pass

@st.cache_resource
def init_model():
    # Mise en cache des modèles/connexions
    pass
```

### Optimisation DataFrames
```python
# Utiliser des types optimaux
df = df.astype({
    'ID': 'int32',
    'MONTANT': 'float32',
    'DATE': 'datetime64[ns]'
})

# Éviter les copies inutiles
df = df.copy() if necessary else df
```

## 🔍 Debugging

### Logs locaux
```python
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

logger.info("Application démarrée")
logger.error("Erreur dans le calcul ECL")
```

### Debug Streamlit
```bash
streamlit run app.py --logger.level=debug
```

## 📞 Support post-déploiement

### Monitoring
- Uptime monitoring (UptimeRobot, Pingdom)
- Error tracking (Sentry)
- Performance monitoring (New Relic)

### Maintenance
- Mises à jour régulières des dépendances
- Backup des données si applicable
- Tests de régression

### Documentation utilisateur
- Guide d'utilisation en ligne
- FAQ
- Vidéos de démonstration

## 🎯 Recommandations finales

1. **Commencer par Streamlit Cloud** pour la simplicité
2. **Migrer vers une solution plus robuste** si le trafic augmente
3. **Implémenter le monitoring** dès le début
4. **Prévoir la scalabilité** avec une architecture évolutive
5. **Maintenir la documentation** à jour

---

**Prêt pour le déploiement !** 🚀

