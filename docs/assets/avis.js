// Formulaire « Donner mon avis » des fiches de l'annuaire IvoireFiable.
// Envoie l'avis au service de réception (Google Apps Script, voir scripts/avis_apps_script.gs).
// L'avis n'est publié qu'après validation manuelle (colonne « Approuvé » de la feuille).
(function () {
  var form = document.querySelector(".avis-form form");
  if (!form) return;
  var status = form.querySelector(".avis-status");
  var loadedAt = Date.now();

  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var data = new FormData(form);
    // Pièges à robots : champ caché rempli, ou envoi en moins de 4 secondes.
    if (data.get("site") || Date.now() - loadedAt < 4000) {
      status.textContent = "Merci ! Votre avis sera publié après vérification.";
      form.reset();
      return;
    }
    var texte = (data.get("texte") || "").trim();
    if (texte.length < 30) {
      status.textContent = "Votre avis doit faire au moins 30 caractères.";
      return;
    }
    var body = new URLSearchParams();
    ["note", "texte", "prenom", "visite", "email"].forEach(function (k) {
      body.append(k, (data.get(k) || "").toString().trim());
    });
    body.append("consent", data.get("consent") ? "oui" : "");
    body.append("id", form.dataset.id);
    body.append("slug", form.dataset.slug);
    body.append("nom", form.dataset.nom);

    var button = form.querySelector("button[type=submit]");
    button.disabled = true;
    status.textContent = "Envoi en cours…";
    fetch(form.dataset.endpoint, { method: "POST", mode: "no-cors", body: body })
      .then(function () {
        form.reset();
        form.querySelectorAll("input, textarea, button").forEach(function (el) { el.disabled = true; });
        status.textContent = "Merci ! Votre avis a bien été reçu. Il sera publié après vérification, en général sous quelques jours.";
      })
      .catch(function () {
        button.disabled = false;
        status.textContent = "L'envoi a échoué. Vérifiez votre connexion et réessayez.";
      });
  });
})();
