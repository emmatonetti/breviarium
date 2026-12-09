// Bréviaire romain — réglages d'affichage et « l'heure de maintenant ».

(function () {
  "use strict";

  var racine = document.body.dataset.racine || ".";
  var html = document.documentElement;

  // ---------------------------------------------------------------------
  // Réglages (langue, taille, thème), gardés dans le navigateur.

  function lire() {
    try { return JSON.parse(localStorage.getItem("breviaire") || "{}"); } catch (e) { return {}; }
  }
  function ecrire(p) {
    try { localStorage.setItem("breviaire", JSON.stringify(p)); } catch (e) {}
  }
  var prefs = lire();

  function appliquer() {
    if (prefs.langue && prefs.langue !== "deux") html.dataset.langue = prefs.langue; else delete html.dataset.langue;
    if (prefs.theme && prefs.theme !== "auto") html.dataset.theme = prefs.theme; else delete html.dataset.theme;
    html.style.setProperty("--pas", String(prefs.taille || 0));
    document.querySelectorAll('input[name="langue"]').forEach(function (i) { i.checked = i.value === (prefs.langue || "deux"); });
    document.querySelectorAll('input[name="theme"]').forEach(function (i) { i.checked = i.value === (prefs.theme || "auto"); });
  }

  document.addEventListener("change", function (e) {
    var t = e.target;
    if (t.name === "langue" || t.name === "theme") {
      prefs[t.name] = t.value;
      ecrire(prefs);
      appliquer();
    }
  });
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-taille]");
    if (b) {
      var pas = Number(b.dataset.taille);
      prefs.taille = pas === 0 ? 0 : Math.max(-2, Math.min(5, (prefs.taille || 0) + pas));
      ecrire(prefs);
      appliquer();
      return;
    }
    // Fermer le panneau de réglages en cliquant ailleurs.
    document.querySelectorAll("details.reglages[open]").forEach(function (d) {
      if (!d.contains(e.target)) d.removeAttribute("open");
    });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") document.querySelectorAll("details.reglages[open]").forEach(function (d) { d.removeAttribute("open"); });
  });
  appliquer();

  // ---------------------------------------------------------------------
  // Quelle heure dire maintenant ? Avant 4 h du matin, on est encore dans
  // la journée de la veille : ce sont ses Complies. Les plages se modifient
  // ici facilement.

  var PLAGES = [
    // [à partir de (heures décimales), heure]
    [0, "complies-veille"],
    [4, "matines"],
    [6.5, "laudes"],
    [8.5, "prime"],
    [9.5, "tierce"],
    [11.5, "sexte"],
    [14, "none"],
    [17, "vepres"],
    [20.5, "complies"],
  ];
  var NOMS = {
    matines: "Matines", laudes: "Laudes", prime: "Prime", tierce: "Tierce",
    sexte: "Sexte", none: "None", vepres: "Vêpres", complies: "Complies",
  };

  function iso(d) {
    var m = String(d.getMonth() + 1).padStart(2, "0");
    var j = String(d.getDate()).padStart(2, "0");
    return d.getFullYear() + "-" + m + "-" + j;
  }

  function maintenant(d) {
    d = d || new Date();
    var h = d.getHours() + d.getMinutes() / 60;
    var choix = PLAGES[0][1];
    PLAGES.forEach(function (p) { if (h >= p[0]) choix = p[1]; });
    if (choix === "complies-veille") {
      var veille = new Date(d.getFullYear(), d.getMonth(), d.getDate() - 1);
      return { date: iso(veille), heure: "complies" };
    }
    return { date: iso(d), heure: choix };
  }

  var m = maintenant();

  // Sur petit écran, faire défiler la rangée d'onglets jusqu'à l'heure ouverte.
  var actif = document.querySelector('.onglets [aria-current="page"]');
  if (actif && actif.parentElement.scrollWidth > actif.parentElement.clientWidth) {
    var rangee = actif.parentElement;
    rangee.scrollLeft = actif.offsetLeft - (rangee.clientWidth - actif.offsetWidth) / 2;
  }

  // Flèches du clavier : jour précédent ou suivant.
  document.addEventListener("keydown", function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey || /input|textarea|select/i.test(e.target.tagName)) return;
    var rel = e.key === "ArrowLeft" ? "prev" : e.key === "ArrowRight" ? "next" : null;
    var a = rel && document.querySelector('.navigation-jours a[rel="' + rel + '"]');
    if (a) location.href = a.href;
  });

  // Page d'un jour : signaler l'heure en cours.
  var jour = document.querySelector("main.jour");
  if (jour && jour.dataset.date === m.date) {
    var li = jour.querySelector('[data-heure="' + m.heure + '"]');
    if (li) li.classList.add("maintenant");
  }

  // Accueil : proposer l'heure du moment.
  var donnees = document.getElementById("jours-donnees");
  if (donnees) {
    var jours = {};
    try { jours = JSON.parse(donnees.textContent); } catch (e) {}
    var info = jours[m.date];
    var lien = document.getElementById("maintenant-lien");
    var tous = document.getElementById("aujourdhui-lien");
    var aujourdhui = iso(new Date());
    document.querySelectorAll('.case[data-date="' + aujourdhui + '"]').forEach(function (c) {
      c.classList.add("aujourdhui");
      c.setAttribute("aria-current", "date");
    });
    if (info) {
      document.getElementById("maintenant-date").textContent =
        info.date.charAt(0).toUpperCase() + info.date.slice(1);
      document.getElementById("maintenant-heure").textContent = NOMS[m.heure];
      document.getElementById("maintenant-jour").textContent = info.nom;
      lien.href = racine + "/" + m.date + "/" + m.heure + ".html";
      lien.textContent = "Ouvrir les " + NOMS[m.heure];
      if (m.heure === "none" || m.heure === "prime" || m.heure === "tierce" || m.heure === "sexte") {
        lien.textContent = "Ouvrir " + NOMS[m.heure];
      }
      tous.href = racine + "/" + m.date + "/index.html";
      var signet = document.getElementById("signet-accueil");
      if (signet) signet.dataset.couleur = info.couleur;
    } else {
      document.getElementById("maintenant-jour").textContent =
        "Le site ne contient pas encore la date d’aujourd’hui : il faut le régénérer.";
      lien.removeAttribute("href");
      lien.setAttribute("aria-disabled", "true");
      lien.textContent = "Date absente du site";
    }
  }
})();
