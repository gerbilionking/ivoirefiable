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
 * Modération : chaque avis reçu arrive en ligne dans l'onglet « Avis ».
 * Cocher « Approuvé » pour le publier (il apparaîtra sur le site à la prochaine
 * publication). Ne jamais modifier le texte d'un avis, sauf pour retirer une donnée
 * personnelle (numéro de téléphone, nom d'un employé…).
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

// Réception d'un avis envoyé depuis une fiche.
function doPost(e) {
  var p = (e && e.parameter) || {};
  var note = parseInt(p.note, 10);
  var avis = texte_(p.texte, 2000);
  var prenom = texte_(p.prenom, 40);
  var id = texte_(p.id, 40);
  var ok = note >= 1 && note <= 5 && avis.length >= 30 && prenom && /^[nwr]\d+$/.test(id)
           && p.consent === "oui" && !p.site;
  if (ok) {
    var lock = LockService.getScriptLock();
    lock.waitLock(10000);
    try {
      var sh = onglet_();
      sh.appendRow([new Date(), id, texte_(p.slug, 200), texte_(p.nom, 200), note, prenom, avis,
                    texte_(p.visite, 7), texte_(p.email, 120), false, ""]);
      sh.getRange(sh.getLastRow(), 10).insertCheckboxes();
    } finally {
      lock.releaseLock();
    }
  }
  return ContentService.createTextOutput(ok ? "ok" : "refusé");
}

// Liste des avis approuvés, lue par scripts/import_avis.py (sans les e-mails).
function doGet() {
  var rows = onglet_().getDataRange().getValues().slice(1);
  var out = rows.filter(function (r) { return r[9] === true; }).map(function (r) {
    return {
      id: String(r[1]),
      recu: Utilities.formatDate(new Date(r[0]), "GMT", "yyyy-MM-dd"),
      note: Number(r[4]),
      prenom: String(r[5]),
      texte: String(r[6]),
      visite: String(r[7] || ""),
      approved: true
    };
  });
  return ContentService.createTextOutput(JSON.stringify(out))
    .setMimeType(ContentService.MimeType.JSON);
}
