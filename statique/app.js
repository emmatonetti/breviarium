// Bréviaire romain — réglages d'affichage, menu « Autre office »
// et ouverture de l'office du moment sur la page d'accueil.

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
    // Un seul menu ouvert à la fois ; un clic ailleurs les ferme.
    document.querySelectorAll("details.menu[open], details.reglages[open]").forEach(function (d) {
      if (!d.contains(e.target)) d.removeAttribute("open");
    });
  });

  appliquer();

  // ---------------------------------------------------------------------
  // Menu « Autre office » : ouvrir le jour et l'heure choisis.

  document.addEventListener("submit", function (e) {
    var f = e.target.closest("form.choix");
    if (!f) return;
    e.preventDefault();
    var date = f.elements.date.value;
    var heure = f.elements.heure.value;
    if (!date) return;
    location.href = racine + "/" + date + "/" + heure + ".html";
  });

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

  // Page d'un jour : signaler l'heure en cours.
  var jour = document.querySelector("main.jour");
  if (jour && jour.dataset.date === m.date) {
    var li = jour.querySelector('[data-heure="' + m.heure + '"]');
    if (li) li.classList.add("maintenant");
  }

  // Calendrier : entourer aujourd'hui.
  document.querySelectorAll('.case[data-date="' + iso(new Date()) + '"]').forEach(function (c) {
    c.classList.add("aujourdhui");
    c.setAttribute("aria-current", "date");
  });

  // Sur petit écran, faire défiler la rangée d'onglets jusqu'à l'heure ouverte.
  function centrerOnglet() {
    var actif = document.querySelector('.onglets [aria-current="page"]');
    if (actif && actif.parentElement.scrollWidth > actif.parentElement.clientWidth) {
      var rangee = actif.parentElement;
      rangee.scrollLeft = actif.offsetLeft - rangee.offsetLeft - (rangee.clientWidth - actif.offsetWidth) / 2;
    }
  }
  centrerOnglet();

  // Flèches du clavier : jour précédent ou suivant.
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      document.querySelectorAll("details.menu[open], details.reglages[open]").forEach(function (d) { d.removeAttribute("open"); });
      return;
    }
    if (e.altKey || e.ctrlKey || e.metaKey || /input|textarea|select/i.test(e.target.tagName)) return;
    var rel = e.key === "ArrowLeft" ? "prev" : e.key === "ArrowRight" ? "next" : null;
    var a = rel && document.querySelector('.navigation-jours a[rel="' + rel + '"]');
    if (a) location.href = a.href;
  });

  // ---------------------------------------------------------------------
  // Accueil : afficher directement l'office du moment, sans changer d'adresse.
  // La page de l'office est chargée, puis son contenu est placé ici ; ses
  // liens sont réécrits pour rester justes depuis l'accueil.

  var zone = document.getElementById("office-du-moment");
  if (!zone) return;

  var adresse = new URL(racine + "/" + m.date + "/" + m.heure + ".html", location.href);

  function absolus(racineElt) {
    racineElt.querySelectorAll("a[href]").forEach(function (a) {
      a.setAttribute("href", new URL(a.getAttribute("href"), adresse).href);
    });
    return racineElt;
  }

  // Le menu « Autre office » propose le jour et l'heure affichés.
  document.querySelectorAll("form.choix").forEach(function (f) {
    if (f.elements.date) f.elements.date.value = m.date;
    if (f.elements.heure) f.elements.heure.value = m.heure;
  });

  fetch(adresse.href)
    .then(function (r) {
      if (!r.ok) throw new Error(String(r.status));
      return r.text();
    })
    .then(function (texte) {
      var doc = new DOMParser().parseFromString(texte, "text/html");
      var office = doc.querySelector("main.office");
      if (!office) throw new Error("page sans office");

      // Le titre de l'heure devient un h2 : le h1 de l'accueil est le nom du site.
      var h1 = office.querySelector("h1");
      if (h1) {
        var h2 = document.createElement("h2");
        h2.className = h1.className;
        h2.setAttribute("lang", "la");
        h2.innerHTML = h1.innerHTML;
        h1.replaceWith(h2);
      }
      zone.replaceChildren.apply(zone, Array.from(absolus(office).childNodes));

      var nav = doc.querySelector(".navigation-jours");
      var onglets = doc.querySelector(".onglets");
      if (nav) document.querySelector(".barre .navigation-jours").replaceWith(absolus(nav));
      if (onglets) document.querySelector(".barre .onglets").replaceWith(absolus(onglets));
      var signet = doc.querySelector(".signet");
      var ici = document.getElementById("signet-accueil");
      if (signet && ici) ici.dataset.couleur = signet.dataset.couleur;
      centrerOnglet();
    })
    .catch(function () {
      // Page ouverte depuis le disque (file://) : le chargement est impossible,
      // on ouvre simplement la page de l'office. Date hors du site : on le dit.
      if (location.protocol === "file:") { location.replace(adresse.href); return; }
      zone.innerHTML = "";
      var p = document.createElement("p");
      p.className = "attente";
      p.innerHTML = "Le site ne contient pas encore l’office de ce jour. " +
        "Choisis une date dans le <a href=\"calendrier.html\">calendrier</a>.";
      zone.appendChild(p);
    });
})();
