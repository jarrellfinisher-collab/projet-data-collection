import os
import streamlit as st
import pandas as pd
import altair as alt
from scraping import scraper_books, nettoyer_books, scraper_gaaraas, nettoyer_gaaraas
from scraping import scraper_dakarauto, nettoyer_dakarauto
from scraping import sauvegarder_bdd, lire_bdd
from bulletins import lire_bulletin, nettoyer_bulletins

LIEN_KOBO = "https://ee.kobotoolbox.org/x/dhUDjoGk"
LIEN_GOOGLE_FORMS = "https://docs.google.com/forms/d/e/1FAIpQLSd07PRrxzR8VP9DJFUkZL5_wureUMV6FEwgYAl8W-SMqrKIbw/viewform"

st.set_page_config(page_title="Projet Data Collection", layout="wide")

st.markdown("""
<style>
[data-testid="stMetric"] {
    background-color: rgba(15, 118, 110, 0.08);
    border: 1px solid rgba(15, 118, 110, 0.25);
    border-radius: 10px;
    padding: 12px 16px;
}
.bandeau {
    background: linear-gradient(90deg, #0F766E, #14B8A6);
    padding: 28px 32px;
    border-radius: 14px;
    margin-bottom: 20px;
}
.bandeau h1, .bandeau p {
    color: white;
    margin: 0;
    padding: 0;
}
.bandeau p {
    margin-top: 6px;
    opacity: 0.9;
}
</style>
""", unsafe_allow_html=True)

# les 4 sources : nom affiche -> table de la base, variables
SOURCES = {
    "Books to Scrape": {
        "table": "books",
        "variables": "titre, prix, disponibilité, nombre de produits sur la page, note, nombre de reviews, description, catégorie, tax"
    },
    "Gaaraas (voitures)": {
        "table": "gaaraas",
        "variables": "marque, modèle, année, prix, kilométrage, boîte de vitesses, région"
    },
    "Dakar-Auto (motos)": {
        "table": "dakarauto",
        "variables": "marque, modèle, année, prix, kilométrage, catégorie, état, quartier, région"
    },
    "Bulletins météo (ANACIM)": {
        "table": "bulletins",
        "variables": "année, mois, station, Tmax (max et min), Tmin (max et min)"
    }
}


@st.cache_data(ttl=60)
def charger_table(nom_table):
    try:
        return lire_bdd(nom_table)
    except Exception:
        return pd.DataFrame()


def filtre_multi(df, colonne, titre):
    # si rien n'est choisi, on garde tout
    choix = st.multiselect(titre, sorted(df[colonne].dropna().unique().tolist()))
    if len(choix) > 0:
        df = df[df[colonne].isin(choix)]
    return df


def filtre_intervalle(df, colonne, titre, entier=False):
    mini = df[colonne].min()
    maxi = df[colonne].max()
    if entier:
        mini = int(mini)
        maxi = int(maxi)
    else:
        mini = float(mini)
        maxi = float(maxi)
    if mini < maxi:
        valeurs = st.slider(titre, mini, maxi, (mini, maxi))
        df = df[(df[colonne] >= valeurs[0]) & (df[colonne] <= valeurs[1])]
    return df


def fmt(nombre):
    # 3700000 -> "3 700 000"
    return "{:,}".format(int(nombre)).replace(",", " ")


def graphique_barres(serie, horizontal=True):
    # serie = resultat d'un value_counts() ou d'un groupby().mean()
    donnees = serie.reset_index()
    donnees.columns = ["valeur", "nombre"]
    if horizontal:
        graphique = alt.Chart(donnees).mark_bar(color="#0F766E").encode(
            x=alt.X("nombre:Q", title=None),
            y=alt.Y("valeur:N", sort="-x", title=None),
            tooltip=["valeur", "nombre"]
        )
    else:
        graphique = alt.Chart(donnees).mark_bar(color="#0F766E").encode(
            x=alt.X("valeur:O", sort=None, title=None),
            y=alt.Y("nombre:Q", title=None),
            tooltip=["valeur", "nombre"]
        )
    st.altair_chart(graphique)


def graphique_ligne(serie):
    donnees = serie.reset_index()
    donnees.columns = ["periode", "valeur"]
    graphique = alt.Chart(donnees).mark_line(point=True, color="#0F766E").encode(
        x=alt.X("periode:O", sort=None, title=None),
        y=alt.Y("valeur:Q", scale=alt.Scale(zero=False), title=None),
        tooltip=["periode", "valeur"]
    )
    st.altair_chart(graphique)


# noms des colonnes affiches dans les tableaux
COLONNES = {
    "prix": st.column_config.NumberColumn("Prix"),
    "annee": st.column_config.NumberColumn("Année", format="%d"),
    "kilometrage": st.column_config.NumberColumn("Kilométrage", format="%d"),
    "marque": st.column_config.TextColumn("Marque"),
    "modele": st.column_config.TextColumn("Modèle"),
    "categorie": st.column_config.TextColumn("Catégorie"),
    "etat": st.column_config.TextColumn("État"),
    "region": st.column_config.TextColumn("Région"),
    "boite_vitesses": st.column_config.TextColumn("Boîte de vitesses"),
    "disponibilite": st.column_config.TextColumn("Disponibilité"),
    "nb_reviews": st.column_config.NumberColumn("Reviews"),
    "nb_produits_page": st.column_config.NumberColumn("Produits sur la page"),
    "station": st.column_config.TextColumn("Station"),
    "mois": st.column_config.TextColumn("Mois"),
    "tmax_maxmax": st.column_config.NumberColumn("Tmax max (°C)", format="%.1f"),
    "tmax_minmax": st.column_config.NumberColumn("Tmax min (°C)", format="%.1f"),
    "tmin_maxmin": st.column_config.NumberColumn("Tmin max (°C)", format="%.1f"),
    "tmin_minmin": st.column_config.NumberColumn("Tmin min (°C)", format="%.1f")
}


def afficher_tableau(df):
    st.dataframe(df, column_config=COLONNES, hide_index=True)


def bouton_telechargement(df, nom_fichier):
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("Télécharger ces données (CSV)", csv, file_name=nom_fichier, mime="text/csv")


# ---------------------------------------------------------
# Menu
# ---------------------------------------------------------
st.sidebar.title("Data Collection")
menu = st.sidebar.radio("Navigation", ["Accueil", "Scraping", "Données brutes", "Dashboard", "Évaluation"])
st.sidebar.divider()
st.sidebar.caption("Projet d'examen : web scraping, nettoyage de données et déploiement Streamlit.")


# ---------------------------------------------------------
# PAGE : accueil
# ---------------------------------------------------------
def page_accueil():
    st.markdown("""
    <div class="bandeau">
        <h1>Projet Data Collection</h1>
        <p>Collecte, nettoyage et visualisation de données issues de quatre sources.</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Livres", fmt(len(charger_table("books"))))
    col2.metric("Annonces voitures", fmt(len(charger_table("gaaraas"))))
    col3.metric("Annonces motos", fmt(len(charger_table("dakarauto"))))
    col4.metric("Lignes de bulletins", fmt(len(charger_table("bulletins"))))

    st.subheader("Que faire dans l'application ?")
    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.markdown("**Scraping**")
            st.write("Lancer la collecte sur plusieurs pages avec Selenium, ou charger des bulletins PDF.")
        with st.container(border=True):
            st.markdown("**Dashboard**")
            st.write("Filtrer les données nettoyées et consulter les graphiques.")
    with col2:
        with st.container(border=True):
            st.markdown("**Données brutes**")
            st.write("Télécharger les exports non nettoyés de l'extension Web Scraper.")
        with st.container(border=True):
            st.markdown("**Évaluation**")
            st.write("Donner votre avis sur l'application (Kobo ou Google Forms).")

    with st.expander("Les sources de données"):
        for nom in SOURCES:
            st.markdown("**" + nom + "** : " + SOURCES[nom]["variables"])


# ---------------------------------------------------------
# PAGE : scraping
# ---------------------------------------------------------
def page_scraping():
    st.title("Scraping")

    col_gauche, col_droite = st.columns([2, 1])

    with col_gauche:
        source = st.selectbox("Source", list(SOURCES.keys()))

        if source == "Bulletins météo (ANACIM)":
            st.write("Charge un ou plusieurs bulletins climatologiques mensuels (PDF).")
            fichiers_pdf = st.file_uploader("Bulletins PDF", type="pdf", accept_multiple_files=True)
            lancer = st.button("Extraire les données", type="primary")
        else:
            nb_pages = st.number_input("Nombre de pages à scraper", min_value=1, max_value=100, value=2)
            if source == "Books to Scrape":
                st.caption("Chaque livre est ouvert un par un : commence avec peu de pages.")
            lancer = st.button("Lancer le scraping", type="primary")

    with col_droite:
        with st.container(border=True):
            st.markdown("**Variables extraites**")
            st.write(SOURCES[source]["variables"])

    if not lancer:
        return

    if source == "Bulletins météo (ANACIM)":
        if len(fichiers_pdf) == 0:
            st.warning("Charge au moins un PDF.")
            return
        lignes = []
        for fichier in fichiers_pdf:
            lignes = lignes + lire_bulletin(fichier)
        if len(lignes) == 0:
            st.error("Aucune donnée trouvée dans ces fichiers.")
            return
        df = nettoyer_bulletins(lignes)
        sauvegarder_bdd(df, "bulletins")
    else:
        with st.status("Scraping en cours, merci de patienter...", expanded=True) as statut:
            st.write("Ouverture du navigateur et lecture des " + str(int(nb_pages)) + " page(s)...")
            if source == "Books to Scrape":
                df_brut = scraper_books(int(nb_pages))
                st.write("Nettoyage des données...")
                df = nettoyer_books(df_brut)
                sauvegarder_bdd(df, "books")
            elif source == "Gaaraas (voitures)":
                df_brut = scraper_gaaraas(int(nb_pages))
                st.write("Nettoyage des données...")
                df = nettoyer_gaaraas(df_brut)
                sauvegarder_bdd(df, "gaaraas")
            else:
                df_brut = scraper_dakarauto(int(nb_pages))
                st.write("Nettoyage des données...")
                df = nettoyer_dakarauto(df_brut)
                sauvegarder_bdd(df, "dakarauto")
            statut.update(label="Scraping terminé", state="complete", expanded=False)

    st.cache_data.clear()
    st.success(str(len(df)) + " lignes récupérées et enregistrées dans la base.")
    afficher_tableau(df)
    bouton_telechargement(df, SOURCES[source]["table"] + "_propre.csv")


# ---------------------------------------------------------
# PAGE : donnees brutes
# ---------------------------------------------------------
def page_brutes():
    st.title("Données brutes")
    st.write("Données non nettoyées : exports de l'extension Web Scraper, et tableau des bulletins météo tel que lu dans les PDF.")

    fichiers = {
        "Books to Scrape": "data/books_brut.csv",
        "Gaaraas (voitures)": "data/gaaraas_brut.csv",
        "Dakar-Auto (motos)": "data/dakarauto_brut.csv",
        "Bulletins météo (ANACIM)": "data/bulletins_brut.csv"
    }

    onglets = st.tabs(list(fichiers.keys()))
    i = 0
    for nom in fichiers:
        chemin = fichiers[nom]
        with onglets[i]:
            if os.path.exists(chemin):
                df = pd.read_csv(chemin)
                col1, col2 = st.columns(2)
                col1.metric("Lignes", fmt(len(df)))
                col2.metric("Colonnes", len(df.columns))
                st.dataframe(df.head(20))
                with open(chemin, "rb") as f:
                    st.download_button("Télécharger " + os.path.basename(chemin), f,
                                       file_name=os.path.basename(chemin), mime="text/csv")
            else:
                st.info("Le fichier " + chemin + " n'est pas encore disponible.")
        i = i + 1


# ---------------------------------------------------------
# PAGE : dashboard
# ---------------------------------------------------------
def dashboard_books(df):
    with st.expander("Filtres", expanded=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            df = filtre_multi(df, "categorie", "Catégorie")
        with col2:
            df = filtre_multi(df, "note", "Note")
        with col3:
            df = filtre_intervalle(df, "prix", "Prix (£)")

    if len(df) == 0:
        st.warning("Aucun livre ne correspond aux filtres.")
        return df

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Livres", fmt(len(df)))
    col2.metric("Prix moyen (£)", round(df["prix"].mean(), 2))
    col3.metric("Note moyenne", round(df["note"].mean(), 2))
    col4.metric("En stock", str(round(100 * (df["disponibilite"] == "En stock").mean())) + " %")

    onglet_graphiques, onglet_donnees = st.tabs(["Graphiques", "Données"])
    with onglet_graphiques:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Top 10 des catégories")
            graphique_barres(df["categorie"].value_counts().head(10))
        with col2:
            st.subheader("Répartition des notes")
            graphique_barres(df["note"].value_counts().sort_index(), horizontal=False)
        st.subheader("Prix moyen par catégorie (top 10)")
        graphique_barres(df.groupby("categorie")["prix"].mean().sort_values(ascending=False).head(10).round(2))
    with onglet_donnees:
        afficher_tableau(df)
    return df


def dashboard_gaaraas(df):
    with st.expander("Filtres", expanded=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            df = filtre_multi(df, "marque", "Marque")
        with col2:
            df = filtre_multi(df, "boite_vitesses", "Boîte de vitesses")
        with col3:
            df = filtre_intervalle(df, "annee", "Année", entier=True)

    if len(df) == 0:
        st.warning("Aucune annonce ne correspond aux filtres.")
        return df

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Annonces", fmt(len(df)))
    col2.metric("Prix médian (FCFA)", fmt(df["prix"].median()))
    col3.metric("Kilométrage médian", fmt(df["kilometrage"].median()) if df["kilometrage"].notna().any() else "0")
    col4.metric("Année médiane", str(int(df["annee"].median())))

    onglet_graphiques, onglet_donnees = st.tabs(["Graphiques", "Données"])
    with onglet_graphiques:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Top 10 des marques")
            graphique_barres(df["marque"].value_counts().head(10))
        with col2:
            st.subheader("Type de boîte de vitesses")
            graphique_barres(df["boite_vitesses"].value_counts())
        st.subheader("Nombre d'annonces par année")
        graphique_barres(df["annee"].value_counts().sort_index(), horizontal=False)
    with onglet_donnees:
        afficher_tableau(df)
    return df


def dashboard_dakarauto(df):
    with st.expander("Filtres", expanded=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            df = filtre_multi(df, "categorie", "Catégorie")
            df = filtre_multi(df, "etat", "État")
        with col2:
            df = filtre_multi(df, "marque", "Marque")
        with col3:
            df = filtre_multi(df, "region", "Région")

    if len(df) == 0:
        st.warning("Aucune annonce ne correspond aux filtres.")
        return df

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Annonces", fmt(len(df)))
    col2.metric("Prix médian (FCFA)", fmt(df["prix"].median()))
    col3.metric("Kilométrage médian", fmt(df["kilometrage"].median()) if df["kilometrage"].notna().any() else "0")
    col4.metric("Année médiane", str(int(df["annee"].median())))

    onglet_graphiques, onglet_donnees = st.tabs(["Graphiques", "Données"])
    with onglet_graphiques:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Top 10 des marques")
            graphique_barres(df["marque"].value_counts().head(10))
        with col2:
            st.subheader("Top 10 des régions")
            graphique_barres(df["region"].value_counts().head(10))
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Motos et scooters")
            graphique_barres(df["categorie"].value_counts())
        with col2:
            st.subheader("Neuf ou occasion")
            graphique_barres(df["etat"].value_counts())
        st.subheader("Nombre d'annonces par année")
        graphique_barres(df["annee"].value_counts().sort_index(), horizontal=False)
    with onglet_donnees:
        afficher_tableau(df)
    return df


def dashboard_bulletins(df):
    with st.expander("Filtres", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            df = filtre_multi(df, "annee", "Année")
        with col2:
            df = filtre_multi(df, "station", "Station")

    if len(df) == 0:
        st.warning("Aucune donnée ne correspond aux filtres.")
        return df

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Lignes", fmt(len(df)))
    col2.metric("Stations", df["station"].nunique())
    col3.metric("Tmax record (°C)", df["tmax_maxmax"].max())
    col4.metric("Tmin record (°C)", df["tmin_minmin"].min())

    df = df.copy()
    df["periode"] = df["annee"].astype(str) + "-" + df["mois_num"].astype(str).str.zfill(2)

    onglet_graphiques, onglet_donnees = st.tabs(["Graphiques", "Données"])
    with onglet_graphiques:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Tmax moyenne par mois")
            graphique_ligne(df.groupby("periode")["tmax_maxmax"].mean().round(1))
        with col2:
            st.subheader("Tmin moyenne par mois")
            graphique_ligne(df.groupby("periode")["tmin_minmin"].mean().round(1))
        st.subheader("Stations les plus chaudes (Tmax moyenne)")
        graphique_barres(df.groupby("station")["tmax_maxmax"].mean().sort_values(ascending=False).head(10).round(1))
    with onglet_donnees:
        afficher_tableau(df)
    return df


def page_dashboard():
    st.title("Dashboard")
    source = st.selectbox("Source", list(SOURCES.keys()))
    df = charger_table(SOURCES[source]["table"])

    if len(df) == 0:
        st.info("Aucune donnée pour cette source. Lance d'abord le scraping.")
        return

    if source == "Books to Scrape":
        df = dashboard_books(df)
    elif source == "Gaaraas (voitures)":
        df = dashboard_gaaraas(df)
    elif source == "Dakar-Auto (motos)":
        df = dashboard_dakarauto(df)
    else:
        df = dashboard_bulletins(df)

    if len(df) > 0:
        bouton_telechargement(df, SOURCES[source]["table"] + "_filtre.csv")


# ---------------------------------------------------------
# PAGE : evaluation
# ---------------------------------------------------------
def page_evaluation():
    st.title("Évaluer l'application")
    st.write("Votre avis nous aide à améliorer l'application. Choisissez l'un des deux formulaires, "
             "il faut environ trois minutes pour le remplir.")

    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.subheader("Formulaire Kobo")
            st.write("Version Kobo Toolbox du formulaire d'évaluation.")
            st.link_button("Ouvrir le formulaire Kobo", LIEN_KOBO, type="primary")
    with col2:
        with st.container(border=True):
            st.subheader("Formulaire Google Forms")
            st.write("Version Google Forms du formulaire d'évaluation.")
            st.link_button("Ouvrir le formulaire Google Forms", LIEN_GOOGLE_FORMS, type="primary")


# ---------------------------------------------------------
# Affichage de la page choisie
# ---------------------------------------------------------
if menu == "Accueil":
    page_accueil()
elif menu == "Scraping":
    page_scraping()
elif menu == "Données brutes":
    page_brutes()
elif menu == "Dashboard":
    page_dashboard()
else:
    page_evaluation()
