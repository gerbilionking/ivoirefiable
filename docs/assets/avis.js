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

  // Affiche tout de suite l'avis publié sur la page de son auteur (avant la mise à jour du site).
  function afficherAvis(a) {
    var ul = document.querySelector(".avis-list");
    if (!ul) {
      ul = document.createElement("ul");
      ul.className = "avis-list";
      var box = document.querySelector(".avis-cta");
      box.parentNode.insertBefore(ul, box.nextSibling);
      var vide = document.querySelector(".fiche p.empty");
      if (vide) vide.remove();
    }
    var li = document.createElement("li");
    li.className = "avis-card nouveau";
    var p = a.prenom || "Vous";
    var head = document.createElement("div"); head.className = "avis-head";
    var av = document.createElement("span"); av.className = "avatar"; av.textContent = p.charAt(0).toUpperCase();
    av.style.background = "hsl(" + (p.split("").reduce(function (s, c) { return s + c.charCodeAt(0); }, 0) % 360) + " 45% 38%)";
    var who = document.createElement("span"); who.className = "who";
    var st = document.createElement("strong"); st.textContent = p;
    var when = document.createElement("span"); when.textContent = "à l'instant";
    who.appendChild(st); who.appendChild(when);
    var stars = document.createElement("span"); stars.className = "stars";
    stars.textContent = "★★★★★".slice(0, a.note) + "☆☆☆☆☆".slice(0, 5 - a.note);
    head.appendChild(av); head.appendChild(who); head.appendChild(stars);
    var txt = document.createElement("p"); txt.textContent = a.texte;
    li.appendChild(head); li.appendChild(txt);
    ul.insertBefore(li, ul.firstChild);
  }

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
    var envoi = { note: +data.get("note"), texte: texte, prenom: (data.get("prenom") || "").toString().trim() };

    function fini(message) {
      form.reset();
      form.querySelectorAll("input, textarea, button").forEach(function (el) { el.disabled = true; });
      status.textContent = message;
    }
    // Réponses du service : "publie", "verification" ou "refuse".
    fetch(form.dataset.endpoint, { method: "POST", body: body })
      .then(function (r) { return r.text(); })
      .then(function (rep) {
        rep = (rep || "").trim();
        if (rep === "publie") {
          afficherAvis(envoi);
          fini("Merci ! Votre avis est publié. Il est visible ci-dessous et apparaîtra pour tous les visiteurs d'ici quelques minutes.");
        } else if (rep === "verification") {
          fini("Merci ! Votre avis a bien été reçu. Il sera relu par notre équipe avant publication, en général sous 24 heures.");
        } else {
          button.disabled = false;
          status.textContent = "Votre avis n'a pas pu être enregistré. Vérifiez la note, le texte (30 caractères minimum), le prénom et la case à cocher.";
        }
      })
      .catch(function () {
        button.disabled = false;
        status.textContent = "L'envoi a échoué. Vérifiez votre connexion et réessayez.";
      });
  });
})();
