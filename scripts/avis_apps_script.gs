/**
 * IvoireFiable — réception et modération des avis de l'annuaire.
 *
 * Installation (une seule fois, environ 5 minutes) :
 *  1. Créer une Google Sheet vide nommée « IvoireFiable — avis ».
 *  2. Menu Extensions → Apps Script. Remplacer le contenu par ce fichier. Enregistrer.
 *  3. Exécuter une fois la fonction `installer` (bouton ▶) et accepter les autorisations.
 *  4. Déployer → Nouveau déploiement → type « Application Web » :
 *       Exécuter en tant que : Moi · Qui a accès : Tout le monde.
 *  5. Copier l'URL du déploiement (…/exec) dans site.yaml → avis_endpoint.
 *
 * Modération (publication immédiate, contrôle après coup) :
 *  - chaque avis reçu arrive en ligne dans l'onglet « Avis » ;
 *  - s'il passe les contrôles automatiques (controle_), « Approuvé » est coché tout de suite :
 *    il sera publié à la prochaine mise à jour automatique du site (toutes les 10 minutes) ;
 *  - sinon il est retenu (case décochée) et la raison est écrite dans « Notes de modération » :
 *    Medy le lit et coche « Approuvé » s'il est correct ;
 *  - pour retirer un avis publié : décocher « Approuvé ».
 * Ne jamais modifier le texte d'un avis, sauf pour retirer une donnée personnelle.
 *
 * Après toute modification de ce fichier : Déployer → Gérer les déploiements → crayon →
 * Version : « Nouvelle version » → Déployer (l'URL /exec reste la même).
 *
 * L'adresse e-mail n'est JAMAIS renvoyée par doGet : elle reste dans la feuille.
 */

var ONGLET = "Avis";
var COLONNES = ["Reçu le", "ID fiche", "Fiche", "Établissement", "Note", "Prénom", "Avis",
                "Visite", "E-mail", "Approuvé", "Notes de modération"];

function installer() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(ONGLET) || ss.insertSheet(ONGLET);
  sh.getRange(1, 1, 1, COLONNES.length).setValues([COLONNES]).setFontWeight("bold");
  sh.setFrozenRows(1);
}

function onglet_() {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(ONGLET);
  if (!sh) { installer(); sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(ONGLET); }
  return sh;
}

function texte_(s, max) {
  return String(s || "").replace(/[\u0000-\u0008\u000B-\u001F]/g, "").trim().slice(0, max);
}

// Mots qui font retenir un avis pour vérification humaine : insultes, et accusations graves
// (risque de diffamation : un avis « ce sont des voleurs » doit être relu avant publication).
var MOTS_RETENUS = ["connard", "connasse", "salope", "pute", "putain", "encule", "enculé", "fdp",
  "ntm", "nique", "niquer", "batard", "bâtard", "abruti", "debile", "débile", "imbecile", "imbécile",
  "cretin", "crétin", "merde", "con ", "conne", "voleur", "voleurs", "escroc", "escrocs",
  "arnaque", "arnaqueur", "arnaqueurs", "brouteur", "brouteurs", "mafia", "corrompu"];

// Contrôles automatiques. Renvoie "" si l'avis peut être publié, sinon la raison.
function controle_(sh, id, avis, prenom, email) {
  var t = " " + avis.toLowerCase().replace(/[.,;:!?()"']/g, " ") + " ";
  if (/https?:\/\/|www\.|\.(com|ci|fr|net|org)\b/i.test(avis)) return "contient un lien";
  if (/(\+?\d[\s.\-]?){8,}/.test(avis)) return "contient un numéro de téléphone";
  if (/[\w.+-]+@[\w-]+\.[\w.]+/.test(avis)) return "contient une adresse e-mail";
  for (var i = 0; i < MOTS_RETENUS.length; i++) {
    var m = MOTS_RETENUS[i].trim();
    if (t.indexOf(" " + m + " ") >= 0) return "mot à vérifier : « " + m + " »";
  }
  var lettres = avis.replace(/[^A-Za-zÀ-ÿ]/g, "");
  if (lettres.length > 20 && lettres.replace(/[^A-ZÀ-Ý]/g, "").length > 0.7 * lettres.length) return "écrit en majuscules";
  if (/(.)\1{5,}/.test(avis)) return "caractères répétés";
  // Comportements suspects sur les dernières 24 h : même texte, même e-mail, rafale sur une fiche
  var rows = sh.getDataRange().getValues().slice(1);
  var depuis = Date.now() - 24 * 3600 * 1000, surFiche = 0;
  for (var r = 0; r < rows.length; r++) {
    var recu = new Date(rows[r][0]).getTime();
    if (recu < depuis) continue;
    if (String(rows[r][6]).trim().toLowerCase() === avis.trim().toLowerCase()) return "texte identique à un autre avis";
    if (email && String(rows[r][8]).toLowerCase() === email.toLowerCase() && String(rows[r][1]) !== id)
      return "même e-mail sur plusieurs fiches en 24 h";
    if (String(rows[r][1]) === id) surFiche++;
  }
  if (surFiche >= 3) return "plus de 3 avis sur cette fiche en 24 h";
  return "";
}

// Réception d'un avis envoyé depuis une fiche.
// Réponses : "publie" (publié automatiquement), "verification" (retenu), "refuse" (invalide).
function doPost(e) {
  var p = (e && e.parameter) || {};
  var note = parseInt(p.note, 10);
  var avis = texte_(p.texte, 2000);
  var prenom = texte_(p.prenom, 40);
  var id = texte_(p.id, 40);
  var email = texte_(p.email, 120);
  var ok = note >= 1 && note <= 5 && avis.length >= 30 && prenom && /^[nwr]\d+$/.test(id)
           && p.consent === "oui" && !p.site;
  if (!ok) return ContentService.createTextOutput("refuse");
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var sh = onglet_();
    var raison = controle_(sh, id, avis, prenom, email);
    sh.appendRow([new Date(), id, texte_(p.slug, 200), texte_(p.nom, 200), note, prenom, avis,
                  // apostrophe : Google Sheets garde « 2026-01 » en texte au lieu d'en faire une date
                  p.visite ? "'" + texte_(p.visite, 7) : "", email, false,
                  raison ? "Retenu automatiquement : " + raison : "Publié automatiquement"]);
    var cell = sh.getRange(sh.getLastRow(), 10);
    cell.insertCheckboxes();
    cell.setValue(!raison);
    return ContentService.createTextOutput(raison ? "verification" : "publie");
  } finally {
    lock.releaseLock();
  }
}

// Liste des avis approuvés, lue par scripts/import_avis.py (sans les e-mails).
function doGet() {
  var tz = SpreadsheetApp.getActiveSpreadsheet().getSpreadsheetTimeZone();
  var rows = onglet_().getDataRange().getValues().slice(1);
  var out = rows.filter(function (r) { return r[9] === true; }).map(function (r) {
    return {
      id: String(r[1]),
      recu: Utilities.formatDate(new Date(r[0]), tz, "yyyy-MM-dd"),
      note: Number(r[4]),
      prenom: String(r[5]),
      texte: String(r[6]),
      visite: r[7] instanceof Date ? Utilities.formatDate(r[7], tz, "yyyy-MM") : String(r[7] || ""),
      approved: true
    };
  });
  return ContentService.createTextOutput(JSON.stringify(out))
    .setMimeType(ContentService.MimeType.JSON);
}
