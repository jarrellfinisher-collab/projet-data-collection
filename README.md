# Projet Data Collection

## Contenu
- `scraping.py` : scraping Selenium + nettoyage + base SQLite (`donnees.db`)
- `app.py` : application Streamlit
- `web_scraper/` : sitemaps à importer dans l'extension Web Scraper (scraping sans nettoyage)
- `formulaires/formulaire_kobo_xlsform.xlsx` : à importer dans Kobo
- `formulaires/creer_google_form.gs` : à exécuter sur script.google.com pour créer le Google Form

## Étapes
1. `pip install -r requirements.txt`
2. `python scraping.py` (crée `donnees.db` et `data/*_propre.csv`)
3. Web Scraper : Create new sitemap > Import sitemap > coller le JSON, lancer, exporter en CSV
   dans `data/books_brut.csv` et `data/gaaraas_brut.csv`
4. Kobo : New project > Upload an XLSForm > déployer, copier le lien dans `LIEN_KOBO` (app.py)
5. Google Forms : lancer `creerFormulaire`, copier le lien dans `LIEN_GOOGLE_FORMS` (app.py)
6. `streamlit run app.py` en local, puis déploiement sur Streamlit Cloud (repo GitHub avec `donnees.db`)
