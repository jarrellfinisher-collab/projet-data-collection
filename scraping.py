from selenium.webdriver.edge.service import Service as EdgeService

import os
import time
import sqlite3
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service


def ouvrir_navigateur():
    # sur Streamlit Cloud, on utilise chromium
    if os.path.exists("/usr/bin/chromium"):
        options = webdriver.ChromeOptions()
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.binary_location = "/usr/bin/chromium"
        service = Service("/usr/bin/chromedriver")
        driver = webdriver.Chrome(service=service, options=options)
    else:
        # en local, on utilise edge
        options = webdriver.EdgeOptions()
        options.binary_location = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
        service_edge = EdgeService("msedgedriver.exe")
        driver = webdriver.Edge(service=service_edge, options=options)
    return driver


# ---------------------------------------------------------
# SOURCE 1 : Books to Scrape
# ---------------------------------------------------------

def scraper_books(nb_pages):
    driver = ouvrir_navigateur()

    # etape 1 : on recupere le lien de chaque livre, page par page
    liste_livres = []
    for page in range(1, nb_pages + 1):
        driver.get("https://books.toscrape.com/catalogue/page-" + str(page) + ".html")
        articles = driver.find_elements(By.CSS_SELECTOR, "article.product_pod")

        # si la page n'existe pas on s'arrete
        if len(articles) == 0:
            break

        for article in articles:
            lien = article.find_element(By.CSS_SELECTOR, "h3 a").get_attribute("href")
            note = article.find_element(By.CSS_SELECTOR, "p.star-rating").get_attribute("class")
            liste_livres.append([lien, note, len(articles)])

    # etape 2 : on ouvre chaque livre pour prendre les autres infos
    donnees = []
    for livre in liste_livres:
        driver.get(livre[0])

        titre = driver.find_element(By.CSS_SELECTOR, "div.product_main h1").text
        prix = driver.find_element(By.CSS_SELECTOR, "p.price_color").text
        dispo = driver.find_element(By.CSS_SELECTOR, "p.availability").text
        categorie = driver.find_elements(By.CSS_SELECTOR, "ul.breadcrumb li")[2].text

        description = ""
        paragraphes = driver.find_elements(By.CSS_SELECTOR, "#product_description ~ p")
        if len(paragraphes) > 0:
            description = paragraphes[0].text

        tax = None
        reviews = None
        lignes = driver.find_elements(By.CSS_SELECTOR, "table.table-striped tr")
        for ligne in lignes:
            nom = ligne.find_element(By.TAG_NAME, "th").text
            valeur = ligne.find_element(By.TAG_NAME, "td").text
            if nom == "Tax":
                tax = valeur
            if nom == "Number of reviews":
                reviews = valeur

        donnees.append({
            "titre": titre,
            "prix": prix,
            "disponibilite": dispo,
            "nb_produits_page": livre[2],
            "note": livre[1],
            "nb_reviews": reviews,
            "description": description,
            "categorie": categorie,
            "tax": tax
        })

    driver.quit()
    return pd.DataFrame(donnees)


def dispo_propre(texte):
    if "In stock" in texte:
        return "En stock"
    else:
        return "Rupture de stock"


def nettoyer_books(df):
    df = df.copy()

    # on garde seulement les chiffres et le point
    df["prix"] = df["prix"].str.replace("[^0-9.]", "", regex=True).astype(float)
    df["tax"] = df["tax"].str.replace("[^0-9.]", "", regex=True).astype(float)

    df["note"] = df["note"].str.replace("star-rating ", "")
    df["note"] = df["note"].map({"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5})

    df["nb_reviews"] = df["nb_reviews"].astype(int)
    df["disponibilite"] = df["disponibilite"].apply(dispo_propre)
    df["titre"] = df["titre"].str.strip()
    df["description"] = df["description"].str.strip()

    df = df.drop_duplicates()
    return df


# ---------------------------------------------------------
# SOURCE 2 : Gaaraas
# ---------------------------------------------------------

def scraper_gaaraas(nb_pages):
    driver = ouvrir_navigateur()

    donnees = []
    liens_vus = []
    for page in range(1, nb_pages + 1):
        driver.get("https://www.gaaraas.com/fr/users/dakar-auto?page=" + str(page))
        time.sleep(2)

        annonces = driver.find_elements(By.CSS_SELECTOR, "a[href*='vehicle_listings']")
        nouvelles = 0

        for annonce in annonces:
            lien = annonce.get_attribute("href")
            texte = annonce.text.replace("\n", " ")

            # on garde seulement les vraies annonces
            if "Prix CFA" not in texte:
                continue
            if lien in liens_vus:
                continue

            liens_vus.append(lien)
            donnees.append({"lien": lien, "texte": texte})
            nouvelles = nouvelles + 1

        # plus de nouvelles annonces = on a depasse la derniere page
        if nouvelles == 0:
            break

    driver.quit()
    return pd.DataFrame(donnees)


def nettoyer_gaaraas(df_brut):
    lignes = []

    for texte in df_brut["texte"]:
        # partie avant le prix : "3 2008 Toyota Corolla Dakar"
        avant = texte.split("Prix CFA")[0]
        mots = avant.split()

        # l'annee est le premier mot de 4 chiffres
        position = -1
        for i in range(len(mots)):
            if mots[i].isdigit() and len(mots[i]) == 4:
                position = i
                break
        if position == -1:
            continue

        annee = int(mots[position])
        region = mots[-1]
        marque = mots[position + 1]
        debut_modele = position + 2
        if marque == "Land":
            marque = "Land Rover"
            debut_modele = position + 3
        modele = " ".join(mots[debut_modele:-1])

        # prix
        apres_prix = texte.split("Prix CFA")[1]
        prix_texte = "".join(apres_prix.split("Kilométrage")[0].split())
        prix = None
        if prix_texte.isdigit():
            prix = int(prix_texte)

        # kilometrage
        km = None
        if "Kilométrage" in texte:
            km_texte = texte.split("Kilométrage")[1].split("km")[0]
            km_texte = "".join(km_texte.split())
            if km_texte.isdigit():
                km = int(km_texte)

        # boite de vitesses : on regarde juste apres le mot Transmission
        boite = None
        if "Transmission" in texte:
            debut = texte.split("Transmission")[1][:20]
            if "Automatique" in debut:
                boite = "Automatique"
            elif "Manuelle" in debut:
                boite = "Manuelle"

        lignes.append({
            "marque": marque,
            "modele": modele,
            "annee": annee,
            "prix": prix,
            "kilometrage": km,
            "boite_vitesses": boite,
            "region": region
        })

    df = pd.DataFrame(lignes)
    df = df.dropna(subset=["prix", "annee"])
    df = df.drop_duplicates()
    return df


# ---------------------------------------------------------
# Base de donnees SQLite (une table par source)
# ---------------------------------------------------------

def sauvegarder_bdd(df, nom_table):
    connexion = sqlite3.connect("donnees.db")
    df.to_sql(nom_table, connexion, if_exists="replace", index=False)
    connexion.close()


def lire_bdd(nom_table):
    connexion = sqlite3.connect("donnees.db")
    df = pd.read_sql("SELECT * FROM " + nom_table, connexion)
    connexion.close()
    return df


# pour lancer le scraping complet en local : python scraping.py
if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)

    print("Scraping Books to Scrape...")
    df_books = nettoyer_books(scraper_books(50))
    df_books.to_csv("data/books_propre.csv", index=False)
    sauvegarder_bdd(df_books, "books")
    print(len(df_books), "livres")

    print("Scraping Gaaraas...")
    df_brut = scraper_gaaraas(100)
    df_gaaraas = nettoyer_gaaraas(df_brut)
    df_gaaraas.to_csv("data/gaaraas_propre.csv", index=False)
    sauvegarder_bdd(df_gaaraas, "gaaraas")
    print(len(df_gaaraas), "annonces")
FAIRE_BOOKS = False

