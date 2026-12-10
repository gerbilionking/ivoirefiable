// Bloc avis des fiches de l'annuaire IvoireFiable :
// - encadré « Notez votre expérience » : une étoile déplie le formulaire, note déjà cochée ;
// - envoi du formulaire au service de réception (Google Apps Script, voir scripts/avis_apps_script.gs) ;
// - tri des avis (plus récents / mieux notés / moins bien notés).
// L'avis n'est publié qu'après validation manuelle (colonne « Approuvé » de la feuille).
(function () {
  // ---------- Tri des avis ----------
  var list = document.querySelector(".avis-list");
  document.querySelectorAll(".avis-sort button").forEach(function (b) {
    b.addEventListener("click", function () {
      document.querySelectorAll(".avis-sort button").forEach(function (x) { x.classList.toggle("on", x === b); });
      var cards = Array.prototype.slice.call(list.children);
      var mode = b.dataset.sort;
      cards.sort(function (a, c) {
        var na = +a.dataset.note, nc = +c.dataset.note;
        var ra = a.dataset.recu || "", rc = c.dataset.recu || "";
        if (mode === "haut" && na !== nc) return nc - na;
        if (mode === "bas" && na !== nc) return na - nc;
        return rc < ra ? -1 : rc > ra ? 1 : 0;
      });
      cards.forEach(function (x) { list.appendChild(x); });
    });
  });

  // ---------- Encadré d'appel + formulaire ----------
  var box = document.querySelector(".avis-cta");
  var form = box && box.querySelector("form");
  if (!form) return;
  var status = form.querySelector(".avis-status");
  var loadedAt = Date.now();
  var stars = box.querySelectorAll(".cta-stars button");

  // Sans JavaScript, le formulaire reste visible ; avec, il est replié derrière les étoiles.
  box.classList.add("collapsed");
  stars.forEach(function (s) { s.tabIndex = 0; });
  box.querySelector(".cta-stars").removeAttribute("aria-hidden");

  function open(note) {
    box.classList.remove("collapsed");
    if (note) {
      var r = form.querySelector('input[name=note][value="' + note + '"]');
      if (r) r.checked = true;
    }
    form.querySelector("textarea").focus();
  }
  stars.forEach(function (s) {
    s.setAttribute("aria-label", s.dataset.note + " sur 5");
    s.addEventListener("click", function () { open(s.dataset.note); });
    s.addEventListener("mouseenter", function () {
      stars.forEach(function (x) { x.classList.toggle("lit", +x.dataset.note <= +s.dataset.note); });
    });
  });
  box.querySelector(".cta-stars").addEventListener("mouseleave", function () {
    stars.forEach(function (x) { x.classList.remove("lit"); });
  });
  box.querySelector(".cta-open").addEventListener("click", function () { open(); });
  if (location.hash === "#donner-avis") open();
  document.querySelectorAll('a[href="#donner-avis"]').forEach(function (a) {
    a.addEventListener("click", function () { setTimeout(function () { open(); }, 0); });
  });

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
