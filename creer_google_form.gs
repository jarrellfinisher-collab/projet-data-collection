// Comment l'utiliser :
// 1. aller sur https://script.google.com et cliquer sur "Nouveau projet"
// 2. coller ce code, puis cliquer sur "Exécuter" (fonction creerFormulaire)
// 3. accepter les autorisations
// 4. les liens du formulaire s'affichent dans le journal d'exécution

var ACCORD = ["Tout à fait en désaccord", "En désaccord", "Neutre", "D’accord", "Tout à fait d’accord"];

function questionChoixUnique(form, titre, choix, obligatoire) {
  var q = form.addMultipleChoiceItem();
  q.setTitle(titre);
  q.setChoiceValues(choix);
  q.setRequired(obligatoire);
  return q;
}

function questionTexte(form, titre, obligatoire) {
  var q = form.addTextItem();
  q.setTitle(titre);
  q.setRequired(obligatoire);
  return q;
}

function questionParagraphe(form, titre, obligatoire) {
  var q = form.addParagraphTextItem();
  q.setTitle(titre);
  q.setRequired(obligatoire);
  return q;
}

function creerFormulaire() {
  var form = FormApp.create("Évaluation de l’application web");
  form.setDescription("Merci de prendre quelques minutes pour évaluer l’application.");
  form.setConfirmationMessage("Merci pour votre précieux retour ! Vos commentaires nous aideront à améliorer l’application.");

  // ---------- SECTION 1 ----------
  form.addSectionHeaderItem().setTitle("SECTION 1 : Informations sur l’évaluateur");

  var date = form.addDateItem();
  date.setTitle("Date de l’évaluation");
  date.setRequired(true);

  questionTexte(form, "Votre nom (facultatif)", false);

  var roles = ["Étudiant", "Enseignant", "Chercheur", "Analyste de données", "Développeur", "Chef de projet", "Autre"];
  var role = questionChoixUnique(form, "Votre rôle / profession", roles, true);

  // page affichée seulement si le rôle = Autre
  var pageAutre = form.addPageBreakItem();
  pageAutre.setTitle("Autre profession");
  questionTexte(form, "Autre profession", true);

  var pageAppareil = form.addPageBreakItem();
  pageAppareil.setTitle("SECTION 1 (suite)");
  questionChoixUnique(form, "Comment avez-vous accédé à l’application ?", ["Ordinateur", "Tablette", "Smartphone"], true);
  var premiere = questionChoixUnique(form, "Est-ce votre première utilisation de l’application ?", ["Oui", "Non"], true);

  // page affichée seulement si première utilisation = Non
  var pageNbFois = form.addPageBreakItem();
  pageNbFois.setTitle("Utilisation précédente");
  questionChoixUnique(form, "Combien de fois l’avez-vous utilisée auparavant ?", ["2 à 3 fois", "4 à 5 fois", "Plus de 5 fois"], false);

  // ---------- SECTION 2 ----------
  var pageS2 = form.addPageBreakItem();
  pageS2.setTitle("SECTION 2 : Première impression et interface");
  questionChoixUnique(form, "L’interface est attrayante et bien conçue", ACCORD, true);
  questionChoixUnique(form, "L’application est facile à naviguer", ACCORD, true);
  questionChoixUnique(form, "Les menus et les boutons sont clairement libellés", ACCORD, true);
  questionChoixUnique(form, "L’application se charge rapidement", ACCORD, true);
  questionChoixUnique(form, "L’application fonctionne bien sur mon appareil", ACCORD, true);

  // ---------- SECTION 3 ----------
  var pageS3 = form.addPageBreakItem();
  pageS3.setTitle("SECTION 3 : Fonctionnalités et performances");
  var fonct = form.addCheckboxItem();
  fonct.setTitle("Quelles fonctionnalités avez-vous testées ?");
  fonct.setChoiceValues(["Collecte (scraping) de données", "Téléchargement", "Remplissage du formulaire", "Tableau de bord des données"]);
  fonct.setRequired(true);
  questionChoixUnique(form, "Les fonctionnalités répondent à mes besoins", ACCORD, true);
  questionChoixUnique(form, "Les fonctionnalités sont faciles à utiliser", ACCORD, true);
  questionChoixUnique(form, "Les résultats fournis sont précis", ACCORD, true);
  questionChoixUnique(form, "L’application m’aide à accomplir mes tâches efficacement", ACCORD, true);
  questionChoixUnique(form, "Les instructions et l’aide sont claires et utiles", ACCORD, true);

  // ---------- SECTION 4 ----------
  var pageS4 = form.addPageBreakItem();
  pageS4.setTitle("SECTION 4 : Problèmes rencontrés");
  var problemes = questionChoixUnique(form, "Avez-vous rencontré des problèmes ou des erreurs ?", ["Oui", "Non"], true);

  // page affichée seulement si problèmes = Oui
  var pageProblemes = form.addPageBreakItem();
  pageProblemes.setTitle("Détails des problèmes");
  var types = form.addCheckboxItem();
  types.setTitle("Quel(s) type(s) de problème(s) ?");
  types.setChoiceValues(["Erreur de chargement", "Problème d’affichage", "Fonctionnalité non fonctionnelle",
                         "Perte de données", "Performance lente", "Interface confuse", "Autre"]);
  questionParagraphe(form, "Veuillez décrire le(s) problème(s) en détail", false);

  // ---------- SECTION 5 ----------
  var pageS5 = form.addPageBreakItem();
  pageS5.setTitle("SECTION 5 : Satisfaction globale");
  var note = form.addScaleItem();
  note.setTitle("Note globale de l’application");
  note.setHelpText("0 à 2 : Médiocre | 3 à 4 : Passable | 5 à 6 : Bon | 7 à 8 : Très bon | 9 à 10 : Excellent");
  note.setBounds(0, 10);
  note.setRequired(true);
  questionChoixUnique(form, "Recommanderiez-vous cette application ?",
    ["Oui, sans hésiter", "Oui, probablement", "Peut-être", "Probablement pas", "Non"], true);
  questionChoixUnique(form, "Utiliseriez-vous cette application à nouveau ?",
    ["Oui, régulièrement", "Oui, occasionnellement", "Peut-être", "Probablement pas", "Non"], true);

  // ---------- SECTION 6 ----------
  var pageS6 = form.addPageBreakItem();
  pageS6.setTitle("SECTION 6 : Suggestions d’amélioration");
  questionParagraphe(form, "Quels sont les principaux points forts de cette application ?", true);
  questionParagraphe(form, "Qu’est-ce qui pourrait être amélioré ?", true);
  questionParagraphe(form, "Quelles fonctionnalités manquantes aimeriez-vous voir ajoutées ?", false);
  questionParagraphe(form, "Commentaires ou suggestions supplémentaires", false);

  // ---------- LOGIQUE CONDITIONNELLE ----------
  // rôle : Autre -> page "Autre profession", sinon on saute cette page
  var choixRole = [];
  for (var i = 0; i < roles.length; i++) {
    if (roles[i] == "Autre") {
      choixRole.push(role.createChoice(roles[i], pageAutre));
    } else {
      choixRole.push(role.createChoice(roles[i], pageAppareil));
    }
  }
  role.setChoices(choixRole);

  // première utilisation : Oui -> on saute la question "combien de fois"
  premiere.setChoices([
    premiere.createChoice("Oui", pageS2),
    premiere.createChoice("Non", pageNbFois)
  ]);

  // problèmes : Non -> on saute les détails
  problemes.setChoices([
    problemes.createChoice("Oui", pageProblemes),
    problemes.createChoice("Non", pageS5)
  ]);

  Logger.log("Lien pour répondre : " + form.getPublishedUrl());
  Logger.log("Lien pour modifier : " + form.getEditUrl());
}
