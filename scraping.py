import os
import time
import sqlite3
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.edge.service import Service as EdgeService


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
        # en local, on utilise edge (msedgedriver.exe doit etre dans le dossier)
        options = webdriver.EdgeOptions()
        options.page_load_strategy = "eager"
        options.binary_location = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
        service_edge = EdgeService("msedgedriver.exe")
        driver = webdriver.Edge(service=service_edge, options=options)
        driver.set_page_load_timeout(60)
    return driver


def ouvrir_page(driver, url):
    # si la page est trop lente, on reessaie 3 fois
    for essai in range(3):
        try:
            driver.get(url)
            return
        except Exception:
            print("page lente, nouvel essai :", url)


# ---------------------------------------------------------
# SOURCE 1 : Books to Scrape
# ---------------------------------------------------------

def scraper_books(nb_pages):
    driver = ouvrir_navigateur()

    # etape 1 : on recupere le lien de chaque livre, page par page
    liste_livres = []
    for page in range(1, nb_pages + 1):
        ouvrir_page(driver, "https://books.toscrape.com/catalogue/page-" + str(page) + ".html")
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
        ouvrir_page(driver, livre[0])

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
        ouvrir_page(driver, "https://www.gaaraas.com/fr/users/dakar-auto?page=" + str(page))
        time.sleep(3)

        annonces = driver.find_elements(By.CSS_SELECTOR, "a[href*='vehicle_listings']")
        nouvelles = 0

        for annonce in annonces:
            lien = annonce.get_attribute("href")
            texte = annonce.text

            # on garde seulement les vraies annonces
            if "PRIX" not in texte.upper():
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


def garder_chiffres(texte):
    chiffres = ""
    for caractere in texte:
        if caractere.isdigit():
            chiffres = chiffres + caractere
    if chiffres == "":
        return None
    return int(chiffres)


def nettoyer_gaaraas(df_brut):
    lignes_df = []

    for texte in df_brut["texte"]:
        lignes = texte.split("\n")

        # on cherche la ligne qui contient seulement PRIX
        position = -1
        for i in range(len(lignes)):
            if lignes[i].strip().upper() == "PRIX":
                position = i
                break
        if position < 2:
            continue

        region = lignes[position - 1].strip()
        titre = lignes[position - 2].split()

        # le titre ressemble a : 2007 Audi S3
        if len(titre) < 2 or not titre[0].isdigit():
            continue
        annee = int(titre[0])
        marque = titre[1]
        debut_modele = 2
        if marque == "Land":
            marque = "Land Rover"
            debut_modele = 3
        modele = " ".join(titre[debut_modele:])

        prix = None
        if position + 1 < len(lignes):
            prix = garder_chiffres(lignes[position + 1])

        km = None
        for j in range(position, len(lignes) - 1):
            if "KILOM" in lignes[j].upper():
                km = garder_chiffres(lignes[j + 1])
                break

        boite = None
        for ligne in lignes[position + 2: position + 8]:
            if "AUTOMATIQUE" in ligne.upper():
                boite = "Automatique"
                break
            if "MANUELLE" in ligne.upper():
                boite = "Manuelle"
                break

        lignes_df.append({
            "marque": marque,
            "modele": modele,
            "annee": annee,
            "prix": prix,
            "kilometrage": km,
            "boite_vitesses": boite,
            "region": region
        })

    df = pd.DataFrame(lignes_df)
    df = df.dropna(subset=["prix", "annee"])
    df = df.drop_duplicates()
    return df


# ---------------------------------------------------------
# SOURCE 3 : Dakar-Auto (motos et scooters)
# ---------------------------------------------------------

def scraper_dakarauto(nb_pages):
    driver = ouvrir_navigateur()

    donnees = []
    liens_vus = []
    for page in range(1, nb_pages + 1):
        ouvrir_page(driver, "https://dakar-auto.com/senegal/motos-and-scooters-3?&page=" + str(page))
        time.sleep(3)

        titres = driver.find_elements(By.CSS_SELECTOR, "h2 a[href*='annonce-']")
        nouvelles = 0

        for titre in titres:
            lien = titre.get_attribute("href")
            if lien in liens_vus:
                continue

            # le bloc de l'annonce = le premier div parent qui contient "Ref."
            bloc = titre.find_element(By.XPATH, "./ancestor::div[contains(., 'Ref.')][1]")
            liens_vus.append(lien)
            donnees.append({"lien": lien, "texte": bloc.text})
            nouvelles = nouvelles + 1

        # plus de nouvelles annonces = on a depasse la derniere page
        if nouvelles == 0:
            break

    driver.quit()
    return pd.DataFrame(donnees)


def nettoyer_dakarauto(df_brut):
    lignes_df = []

    for i in range(len(df_brut)):
        lien = df_brut["lien"][i]
        lignes = df_brut["texte"][i].split("\n")

        # le lien ressemble a : .../motos-and-scooters/occasion/scooters/honda/x-adv/annonce-140010
        morceaux = lien.split("/")
        if len(morceaux) < 10:
            continue
        etat = morceaux[5].capitalize()
        categorie = morceaux[6]
        marque_lien = morceaux[7]
        if categorie == "motos":
            categorie = "Moto"
        else:
            categorie = "Scooter"

        # le titre est la ligne qui finit par une annee : Honda X-ADV 2024
        titre = ""
        for ligne in lignes:
            mots = ligne.split()
            if len(mots) >= 2 and mots[-1].isdigit() and len(mots[-1]) == 4:
                titre = ligne.strip()
                break
        if titre == "":
            continue

        mots = titre.split()
        annee = int(mots[-1])
        nb_mots_marque = len(marque_lien.split("-"))
        marque = " ".join(mots[:nb_mots_marque])
        modele = " ".join(mots[nb_mots_marque:-1])

        # prix, lieu et kilometrage
        prix = None
        lieu = None
        km = None
        for j in range(len(lignes)):
            ligne = lignes[j].strip()
            if "CFA" in ligne and prix is None:
                prix = garder_chiffres(ligne)
                if j + 1 < len(lignes):
                    lieu = lignes[j + 1].strip()
            if ligne.lower().endswith("km") and km is None:
                km = garder_chiffres(ligne)

        # le lieu ressemble a : Virage, Dakar
        quartier = None
        region = None
        if lieu is not None and "," in lieu:
            parties = lieu.split(",")
            quartier = parties[0].strip()
            region = parties[-1].strip()

        lignes_df.append({
            "marque": marque,
            "modele": modele,
            "annee": annee,
            "prix": prix,
            "kilometrage": km,
            "categorie": categorie,
            "etat": etat,
            "quartier": quartier,
            "region": region
        })

    df = pd.DataFrame(lignes_df)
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


# pour lancer le scraping en local : python scraping.py
if __name__ == "__main__":
    # mettre False pour ne pas refaire une source deja scrapee
    FAIRE_BOOKS = False
    FAIRE_GAARAAS = False
    FAIRE_DAKARAUTO = True

    NB_PAGES_BOOKS = 50
    NB_PAGES_GAARAAS = 100
    NB_PAGES_DAKARAUTO = 55

    os.makedirs("data", exist_ok=True)

    if FAIRE_BOOKS:
        print("Scraping Books to Scrape...")
        df_books = nettoyer_books(scraper_books(NB_PAGES_BOOKS))
        df_books.to_csv("data/books_propre.csv", index=False)
        sauvegarder_bdd(df_books, "books")
        print(len(df_books), "livres")

    if FAIRE_GAARAAS:
        print("Scraping Gaaraas...")
        df_brut = scraper_gaaraas(NB_PAGES_GAARAAS)
        df_gaaraas = nettoyer_gaaraas(df_brut)
        df_gaaraas.to_csv("data/gaaraas_propre.csv", index=False)
        sauvegarder_bdd(df_gaaraas, "gaaraas")
        print(len(df_gaaraas), "annonces")

    if FAIRE_DAKARAUTO:
        print("Scraping Dakar-Auto...")
        df_brut = scraper_dakarauto(NB_PAGES_DAKARAUTO)
        df_dakarauto = nettoyer_dakarauto(df_brut)
        df_dakarauto.to_csv("data/dakarauto_propre.csv", index=False)
        sauvegarder_bdd(df_dakarauto, "dakarauto")
        print(len(df_dakarauto), "annonces")
