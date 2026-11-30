import os
import re
import pandas as pd
from pypdf import PdfReader

MOIS = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet",
        "Août", "Septembre", "Octobre", "Novembre", "Décembre"]


def trouver_mois_annee(texte):
    # le titre du bulletin ressemble a : N° 04 Avril 2020
    # (pour novembre et decembre l'annee est sur la ligne suivante)
    position = texte.find("N°")
    debut = texte[position: position + 60]

    mois = None
    for nom in MOIS:
        if nom.lower() in debut.lower():
            mois = nom

    annee = None
    resultat = re.search(r"20[0-9][0-9]", debut)
    if resultat:
        annee = int(resultat.group())

    return mois, annee


def lire_nombre(mot):
    if mot == "NP":
        return None
    mot = mot.replace(",", ".")
    try:
        return float(mot)
    except ValueError:
        return "erreur"


def lire_bulletin(chemin):
    lecteur = PdfReader(chemin)

    # mois et annee : page 1
    mois, annee = trouver_mois_annee(lecteur.pages[0].extract_text())

    # le tableau des stations est sur la derniere page
    texte = lecteur.pages[-1].extract_text()

    lignes_tableau = []
    for ligne in texte.split("\n"):
        mots = ligne.split()
        if len(mots) < 5:
            continue

        valeurs = []
        for mot in mots[-4:]:
            valeurs.append(lire_nombre(mot))
        if "erreur" in valeurs:
            continue

        station = " ".join(mots[:-4])
        lignes_tableau.append({
            "annee": annee,
            "mois": mois,
            "station": station,
            "tmax_maxmax": valeurs[0],
            "tmax_minmax": valeurs[1],
            "tmin_maxmin": valeurs[2],
            "tmin_minmin": valeurs[3]
        })
    return lignes_tableau


def lire_bulletin_brut(chemin):
    # meme lecture que lire_bulletin, mais on garde les valeurs telles quelles
    # (texte, virgules decimales, NP, noms de stations d'origine)
    lecteur = PdfReader(chemin)
    mois, annee = trouver_mois_annee(lecteur.pages[0].extract_text())
    texte = lecteur.pages[-1].extract_text()

    lignes_brutes = []
    for ligne in texte.split("\n"):
        mots = ligne.split()
        if len(mots) < 5:
            continue

        valide = True
        for mot in mots[-4:]:
            if lire_nombre(mot) == "erreur":
                valide = False
        if not valide:
            continue

        lignes_brutes.append({
            "fichier": os.path.basename(chemin),
            "annee": annee,
            "mois": mois,
            "station": " ".join(mots[:-4]),
            "tmax_maxmax": mots[-4],
            "tmax_minmax": mots[-3],
            "tmin_maxmin": mots[-2],
            "tmin_minmin": mots[-1]
        })
    return lignes_brutes


def lire_tous_les_bulletins(dossier, brut=False):
    lignes = []
    if not os.path.exists(dossier):
        print("Le dossier", dossier, "n'existe pas")
        return lignes

    # os.walk parcourt aussi les sous-dossiers (2020, 2021...)
    for chemin_dossier, sous_dossiers, fichiers in os.walk(dossier):
        for nom_fichier in sorted(fichiers):
            if nom_fichier.lower().endswith(".pdf"):
                chemin = os.path.join(chemin_dossier, nom_fichier)
                if brut:
                    nouvelles = lire_bulletin_brut(chemin)
                else:
                    nouvelles = lire_bulletin(chemin)
                print(chemin, ":", len(nouvelles), "lignes")
                lignes = lignes + nouvelles
    return lignes


def nettoyer_bulletins(lignes):
    df = pd.DataFrame(lignes)

    # on supprime les bulletins en double (meme annee, meme mois, meme station)
    df = df.drop_duplicates(subset=["annee", "mois", "station"])

    # nom des stations : on uniformise l'ecriture
    corrections = {"Stlouis": "Saint Louis", "Tamba": "Tambacounda", "Thies": "Thiès",
                   "Kedougou": "Kédougou", "Linguere": "Linguère", "Ranerou": "Ranérou"}
    df["station"] = df["station"].replace(corrections)

    df["mois_num"] = df["mois"].apply(lambda m: MOIS.index(m) + 1)
    df = df.sort_values(["annee", "mois_num", "station"])
    return df


# pour lancer : python bulletins.py  (les PDF sont dans le dossier bulletins)
if __name__ == "__main__":
    from scraping import sauvegarder_bdd

    os.makedirs("data", exist_ok=True)
    lignes = lire_tous_les_bulletins("bulletins")

    if len(lignes) == 0:
        print("Aucune ligne trouvée : vérifie le dossier bulletins")
        raise SystemExit

    # donnees brutes : telles que lues dans les PDF, sans nettoyage
    df_brut = pd.DataFrame(lire_tous_les_bulletins("bulletins", brut=True))
    df_brut.to_csv("data/bulletins_brut.csv", index=False)
    print(len(df_brut), "lignes brutes")

    df = nettoyer_bulletins(lignes)
    df.to_csv("data/bulletins_propre.csv", index=False)
    sauvegarder_bdd(df, "bulletins")
    print(len(df), "lignes")
