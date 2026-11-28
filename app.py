import os
import streamlit as st
import pandas as pd
from scraping import scraper_books, nettoyer_books, scraper_gaaraas, nettoyer_gaaraas
from scraping import sauvegarder_bdd, lire_bdd

# remplacer par les vrais liens des formulaires
LIEN_KOBO = "https://ee.kobotoolbox.org/x/dhUDjoGk"
LIEN_GOOGLE_FORMS = "https://docs.google.com/forms/d/e/1FAIpQLSd07PRrxzR8VP9DJFUkZL5_wureUMV6FEwgYAl8W-SMqrKIbw/viewform"

st.set_page_config(page_title="Projet Data Collection", layout="wide")
st.title("Projet Data Collection")

menu = st.sidebar.radio("Menu", ["Scraping", "Données brutes (Web Scraper)", "Dashboard", "Évaluation"])


# ---------------- PAGE 1 : scraping ----------------
if menu == "Scraping":
    st.header("Scraper des données")

    source = st.selectbox("Source", ["Books to Scrape", "Gaaraas"])
    nb_pages = st.number_input("Nombre de pages à scraper", min_value=1, max_value=100, value=2)
    st.write("Attention : pour Books to Scrape chaque livre est ouvert, donc c'est long.")

    if st.button("Lancer le scraping"):
        with st.spinner("Scraping en cours..."):
            if source == "Books to Scrape":
                df = nettoyer_books(scraper_books(int(nb_pages)))
                sauvegarder_bdd(df, "books")
            else:
                df_brut = scraper_gaaraas(int(nb_pages))
                df = nettoyer_gaaraas(df_brut)
                sauvegarder_bdd(df, "gaaraas")

        st.success(str(len(df)) + " lignes récupérées et enregistrées dans la base")
        st.dataframe(df)


# ---------------- PAGE 2 : donnees brutes ----------------
if menu == "Données brutes (Web Scraper)":
    st.header("Télécharger les données brutes")
    st.write("Ces fichiers viennent de l'extension Web Scraper (sans nettoyage).")

    fichiers = {
        "Books to Scrape": "data/books_brut.csv",
        "Gaaraas": "data/gaaraas_brut.csv"
    }

    for nom in fichiers:
        chemin = fichiers[nom]
        st.subheader(nom)
        if os.path.exists(chemin):
            df = pd.read_csv(chemin)
            st.dataframe(df.head(20))
            with open(chemin, "rb") as f:
                st.download_button("Télécharger " + nom, f, file_name=os.path.basename(chemin))
        else:
            st.warning("Fichier " + chemin + " introuvable")


# ---------------- PAGE 3 : dashboard ----------------
if menu == "Dashboard":
    st.header("Dashboard des données nettoyées")

    source = st.selectbox("Source", ["Books to Scrape", "Gaaraas"])

    if source == "Books to Scrape":
        try:
            df = lire_bdd("books")
        except Exception:
            df = pd.DataFrame()
            st.warning("La table books est vide, lance d'abord le scraping.")

        if len(df) > 0:
            col1, col2, col3 = st.columns(3)
            col1.metric("Nombre de livres", len(df))
            col2.metric("Prix moyen (£)", round(df["prix"].mean(), 2))
            col3.metric("Note moyenne", round(df["note"].mean(), 2))

            st.subheader("Top 10 des catégories")
            st.bar_chart(df["categorie"].value_counts().head(10))

            st.subheader("Répartition des notes")
            st.bar_chart(df["note"].value_counts().sort_index())

            st.subheader("Disponibilité")
            st.bar_chart(df["disponibilite"].value_counts())

            st.subheader("Données")
            st.dataframe(df)

    else:
        try:
            df = lire_bdd("gaaraas")
        except Exception:
            df = pd.DataFrame()
            st.warning("La table gaaraas est vide, lance d'abord le scraping.")

        if len(df) > 0:
            col1, col2, col3 = st.columns(3)
            col1.metric("Nombre d'annonces", len(df))
            col2.metric("Prix moyen (FCFA)", int(df["prix"].mean()))
            col3.metric("Kilométrage moyen", int(df["kilometrage"].mean()))

            st.subheader("Top 10 des marques")
            st.bar_chart(df["marque"].value_counts().head(10))

            st.subheader("Nombre d'annonces par année")
            st.bar_chart(df["annee"].value_counts().sort_index())

            st.subheader("Type de boîte de vitesses")
            st.bar_chart(df["boite_vitesses"].value_counts())

            st.subheader("Données")
            st.dataframe(df)


# ---------------- PAGE 4 : formulaires ----------------
if menu == "Évaluation":
    st.header("Évaluer l'application")
    st.write("Merci de remplir un des deux formulaires.")
    st.link_button("Formulaire Kobo", LIEN_KOBO)
    st.link_button("Formulaire Google Forms", LIEN_GOOGLE_FORMS)