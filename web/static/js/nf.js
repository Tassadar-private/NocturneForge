/* NocturneForge — drobna obsługa interfejsu (bez frameworków).
   1) wysuwane szuflady (logowanie, stan agentów),
   2) otwieranie <dialog id="nf-dialog"> po wstawieniu treści przez htmx,
   3) zamykanie dialogu przyciskami [data-nf-zamknij] i czyszczenie treści,
   4) suwak <-> pole liczbowe ([data-nf-para="id"]). */
(function () {
  "use strict";
  document.documentElement.classList.add("js");

  function gotowe(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }

  gotowe(function () {
    var dialog = document.getElementById("nf-dialog");
    var cialo = document.getElementById("nf-dialog-body");
    var poprzedniFocus = null;

    document.body.addEventListener("htmx:afterSwap", function (e) {
      if (!dialog || !cialo) return;
      if (e.detail.target === cialo || cialo.contains(e.detail.target)) {
        if (!dialog.open) {
          poprzedniFocus = document.activeElement;
          dialog.showModal();
        }
        var cel = cialo.querySelector("[autofocus], input:not([type=hidden]), select, textarea, button");
        if (cel) cel.focus();
      }
    });

    // Żądanie wysłane z dialogu, którego wynik trafił poza dialog (np. „Zapisz mimo to”) zamyka dialog.
    document.body.addEventListener("htmx:afterSwap", function (e) {
      if (!dialog || !dialog.open) return;
      var zrodlo = e.detail.requestConfig && e.detail.requestConfig.elt;
      if (zrodlo && dialog.contains(zrodlo) && !dialog.contains(e.detail.target)) dialog.close();
    });

    document.body.addEventListener("click", function (e) {
      var btn = e.target.closest("[data-nf-zamknij]");
      if (btn && dialog && dialog.open) {
        e.preventDefault();
        dialog.close();
      }
    });

    if (dialog) {
      dialog.addEventListener("close", function () {
        if (cialo) cialo.innerHTML = "";
        if (poprzedniFocus && poprzedniFocus.focus) poprzedniFocus.focus();
      });
      // Klik w tło zamyka dialog.
      dialog.addEventListener("click", function (e) {
        if (e.target === dialog) dialog.close();
      });
    }

    // Suwak i pole liczbowe trzymają tę samą wartość.
    document.body.addEventListener("input", function (e) {
      var para = e.target.getAttribute && e.target.getAttribute("data-nf-para");
      if (!para) return;
      var drugi = document.getElementById(para);
      if (drugi && drugi.value !== e.target.value) drugi.value = e.target.value;
    });

    // Wysuwane szuflady (logowanie: prawy górny róg, agenci i plan budowy: prawy dolny).
    // Uchwyt [data-nf-szuflada] wskazuje szufladę przez aria-controls; bez JS to zwykły link.
    // Otwarcie jednej zamyka drugą; Esc i klik w tło zamykają; focus wraca na uchwyt.
    var tlo = document.querySelector(".szuflada-tlo");
    var uchwyty = Array.prototype.slice.call(document.querySelectorAll("[data-nf-szuflada]"));
    var bezRuchu = function () { return window.matchMedia("(prefers-reduced-motion: reduce)").matches; };
    var szufladaDla = function (u) { return document.getElementById(u.getAttribute("aria-controls")); };
    var otwarta = function (u) { return u.getAttribute("aria-expanded") === "true"; };
    var aktywny = function () { return uchwyty.filter(otwarta)[0] || null; };

    var zamknij = function (u, bezFocusu) {
      var sz = szufladaDla(u);
      if (!sz || !otwarta(u)) return;
      sz.classList.remove("szuflada--otwarta");
      u.setAttribute("aria-expanded", "false");
      if (!aktywny()) document.body.classList.remove("szuflada-aktywna");
      var schowaj = function () {
        if (otwarta(u)) return;
        sz.hidden = true;
        if (tlo && !aktywny()) tlo.hidden = true;
      };
      if (bezRuchu()) schowaj(); else setTimeout(schowaj, 260);
      if (!bezFocusu) u.focus();
    };

    var otworz = function (u) {
      var sz = szufladaDla(u);
      if (!sz) return;
      uchwyty.forEach(function (inny) { if (inny !== u) zamknij(inny, true); });
      sz.hidden = false;
      if (tlo) tlo.hidden = false;
      void sz.offsetWidth; // wymuś przeliczenie, żeby zadziałało przejście
      sz.classList.add("szuflada--otwarta");
      document.body.classList.add("szuflada-aktywna");
      u.setAttribute("aria-expanded", "true");
      // Treść ładowana leniwie: element z hx-trigger="nf-otworz once" dostaje zdarzenie.
      sz.querySelectorAll("[data-nf-laduj]").forEach(function (el) {
        el.dispatchEvent(new CustomEvent("nf-otworz"));
      });
      // Fokus: pierwsze pole formularza, a gdy go nie ma (treść ładowana) — przycisk zamknięcia.
      var pole = sz.querySelector("input:not([type=hidden]), select") || sz.querySelector("[data-nf-szuflada-zamknij]");
      if (pole) pole.focus();
    };

    uchwyty.forEach(function (u) {
      if (!szufladaDla(u)) return;
      u.setAttribute("role", "button");
      u.addEventListener("click", function (e) {
        e.preventDefault();
        if (otwarta(u)) zamknij(u); else otworz(u);
      });
      u.addEventListener("keydown", function (e) {
        if (e.key === " ") { e.preventDefault(); u.click(); }
      });
    });
    document.addEventListener("click", function (e) {
      var u = aktywny();
      if (u && e.target.closest && e.target.closest("[data-nf-szuflada-zamknij]")) zamknij(u);
    });
    document.addEventListener("keydown", function (e) {
      var u = aktywny();
      if (e.key === "Escape" && u && !(dialog && dialog.open)) zamknij(u);
    });
  });
})();
