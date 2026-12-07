(function () {
  "use strict";

  var root = document.documentElement;
  var meta = document.querySelector('meta[name="color-scheme"]');

  function safeRead(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (error) {
      return null;
    }
  }

  function safeWrite(key, value) {
    try {
      if (value === null) {
        window.localStorage.removeItem(key);
      } else {
        window.localStorage.setItem(key, value);
      }
    } catch (error) {
      /* almacenamiento bloqueado: la preferencia vive solo en esta página */
    }
  }

  function themeRadios() {
    return document.querySelectorAll('input[name="theme"]');
  }

  function syncThemeRadios() {
    var stored = safeRead("color-scheme");
    var value = stored === "light" || stored === "dark" ? stored : "system";
    themeRadios().forEach(function (radio) {
      radio.checked = radio.value === value;
    });
  }

  function applyTheme(value) {
    if (value === "light" || value === "dark") {
      meta.content = value;
      root.dataset.theme = value;
      safeWrite("color-scheme", value);
    } else {
      meta.content = "light dark";
      delete root.dataset.theme;
      safeWrite("color-scheme", null);
    }
    syncThemeRadios();
  }

  themeRadios().forEach(function (radio) {
    radio.addEventListener("change", function () {
      if (radio.checked) {
        applyTheme(radio.value);
      }
    });
  });

  window.addEventListener("storage", function (event) {
    if (event.key === "color-scheme") {
      var stored = event.newValue;
      if (stored === "light" || stored === "dark") {
        meta.content = stored;
        root.dataset.theme = stored;
      } else {
        meta.content = "light dark";
        delete root.dataset.theme;
      }
      syncThemeRadios();
    }
  });

  /* Tamaño del texto: multiplica un token, nunca la raíz. */
  var sizeRadios = document.querySelectorAll('input[name="text-size"]');
  var storedSize = safeRead("text-size");
  if (storedSize === "large" || storedSize === "x-large") {
    root.dataset.textSize = storedSize;
  }
  sizeRadios.forEach(function (radio) {
    radio.checked = (storedSize || "normal") === radio.value;
    radio.addEventListener("change", function () {
      if (!radio.checked) {
        return;
      }
      if (radio.value === "normal") {
        delete root.dataset.textSize;
        safeWrite("text-size", null);
      } else {
        root.dataset.textSize = radio.value;
        safeWrite("text-size", radio.value);
      }
    });
  });

  /* Cierre accesible de los menús <details>. */
  var menus = document.querySelectorAll("details.menu");
  document.addEventListener("click", function (event) {
    menus.forEach(function (menu) {
      if (menu.open && !menu.contains(event.target)) {
        menu.open = false;
      }
    });
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      menus.forEach(function (menu) {
        if (menu.open) {
          menu.open = false;
          var summary = menu.querySelector("summary");
          if (summary) {
            summary.focus();
          }
        }
      });
    }
  });

  syncThemeRadios();
})();
