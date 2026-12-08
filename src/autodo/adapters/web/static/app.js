// The web UI's small helpers (friendly-ui, design D9). Everything works without this file:
// the search button opens /jump, removals post to a confirmation page, and toasts stay.
"use strict";

(function () {
  const TEXTS = JSON.parse((document.querySelector("meta[name=autodo-texts]") || {}).content || "{}");
  // A text in the page's language (LNG-002); fields such as {name} are filled in.
  function T(key, fields) {
    let s = TEXTS[key] || key;
    for (const k in fields || {}) s = s.split("{" + k + "}").join(fields[k]);
    return s;
  }
  // ── Quick jump (UIX-011) ─────────────────────────────────────────────────
  const dialog = document.getElementById("jump-dialog");
  const input = document.getElementById("jump-input");
  const list = document.getElementById("jump-results");
  let entries = null;
  let shown = [];
  let active = 0;
  let opener = null;

  function load() {
    if (entries) {
      return Promise.resolve(entries);
    }
    return fetch("/jump.json", { credentials: "same-origin" })
      .then(function (r) { return r.json(); })
      .then(function (data) { entries = data; return entries; });
  }

  function matches(entry, words) {
    const hay = (entry.label + " " + entry.where + " " + entry.keywords).toLowerCase();
    return words.every(function (w) { return hay.indexOf(w) >= 0; });
  }

  function render() {
    const words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
    const first = words[0] || "";
    function rank(e) {
      const label = e.label.toLowerCase();
      if (label.indexOf(first) === 0) { return 0; }
      return label.indexOf(first) >= 0 ? 1 : 2;
    }
    shown = (entries || []).filter(function (e) { return matches(e, words); })
      .map(function (e, i) { return [rank(e), i, e]; })
      .sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; })
      .map(function (x) { return x[2]; })
      .slice(0, 12);
    // Once text is typed, the last result searches everything for it (UIX-011, SRH-005).
    const typed = input.value.trim();
    if (typed) {
      shown.push({
        label: T("jump.search_everything", { text: typed }),
        where: "",
        href: "/search?q=" + encodeURIComponent(typed),
      });
    }
    active = Math.min(active, Math.max(shown.length - 1, 0));
    list.replaceChildren();
    if (!shown.length) {
      const none = document.createElement("li");
      none.className = "muted px-3 py-2 text-sm";
      none.textContent = T("jump.nothing_found");
      list.appendChild(none);
      input.removeAttribute("aria-activedescendant");
      return;
    }
    shown.forEach(function (entry, i) {
      const item = document.createElement("li");
      item.id = "jump-" + i;
      item.setAttribute("role", "option");
      item.setAttribute("aria-selected", i === active ? "true" : "false");
      item.className = "jump-result flex cursor-pointer justify-between gap-3 rounded-field px-3 py-2" +
        (i === active ? " bg-secondary text-secondary-content" : "");
      const label = document.createElement("span");
      label.textContent = entry.label;
      const where = document.createElement("span");
      where.className = "text-sm opacity-75";
      where.textContent = entry.where;
      item.append(label, where);
      item.addEventListener("click", function () { go(entry); });
      list.appendChild(item);
    });
    input.setAttribute("aria-activedescendant", "jump-" + active);
  }

  function go(entry) {
    window.location.assign(entry.href);
  }

  function open() {
    if (!dialog || dialog.open) {
      return;
    }
    opener = document.activeElement;
    input.value = "";
    active = 0;
    dialog.showModal();
    input.focus();
    load().then(render);
  }

  if (dialog) {
    document.querySelectorAll("[data-jump]").forEach(function (link) {
      link.addEventListener("click", function (event) {
        event.preventDefault();
        open();
      });
    });
    input.addEventListener("input", function () { active = 0; render(); });
    input.addEventListener("keydown", function (event) {
      if (event.key === "ArrowDown") {
        active = Math.min(active + 1, shown.length - 1);
        render();
        event.preventDefault();
      } else if (event.key === "ArrowUp") {
        active = Math.max(active - 1, 0);
        render();
        event.preventDefault();
      } else if (event.key === "Enter" && shown[active]) {
        event.preventDefault();
        go(shown[active]);
      }
    });
    dialog.addEventListener("close", function () {
      if (opener && opener.focus) {
        opener.focus();
      }
    });
    document.addEventListener("keydown", function (event) {
      const tag = (event.target && event.target.tagName) || "";
      const typing = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" ||
        (event.target && event.target.isContentEditable);
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        open();
      } else if (event.key === "/" && !typing && !event.ctrlKey && !event.metaKey && !event.altKey) {
        event.preventDefault();
        open();
      }
    });
  }

  // ── Confirmation dialogs (UIX-007.c) ─────────────────────────────────────
  const confirmDialog = document.getElementById("confirm-dialog");
  if (confirmDialog) {
    const title = document.getElementById("confirm-title");
    const body = document.getElementById("confirm-body");
    const ok = confirmDialog.querySelector("[data-confirm-ok]");
    const cancel = confirmDialog.querySelector("[data-confirm-cancel]");
    let pending = null;
    document.querySelectorAll("form[data-confirm-title]").forEach(function (form) {
      form.addEventListener("submit", function (event) {
        if (form.dataset.confirmed === "yes") {
          return;
        }
        event.preventDefault();
        pending = form;
        title.textContent = form.dataset.confirmTitle;
        body.textContent = form.dataset.confirmBody;
        ok.textContent = form.dataset.confirmOk;
        confirmDialog.showModal();
        cancel.focus();
      });
    });
    cancel.addEventListener("click", function () { confirmDialog.close(); });
    ok.addEventListener("click", function () {
      if (!pending) {
        return;
      }
      const flag = document.createElement("input");
      flag.type = "hidden";
      flag.name = "confirm";
      flag.value = "yes";
      pending.appendChild(flag);
      pending.dataset.confirmed = "yes";
      confirmDialog.close();
      pending.requestSubmit();
    });
  }

  // ── Adding an AI model (UIX-009.b): the address is required for "Another compatible service" ──
  document.querySelectorAll("[data-required-for]").forEach(function (field) {
    const form = field.form;
    function sync() {
      const chosen = form.querySelector("input[name=preset]:checked");
      field.required = !!chosen && chosen.value === field.dataset.requiredFor;
    }
    form.querySelectorAll("input[name=preset]").forEach(function (radio) {
      radio.addEventListener("change", sync);
    });
    sync();
  });

  // ── Connecting a mailbox (CON-011): a preset only fills in the form ─────────
  document.querySelectorAll("form.add-mailbox").forEach(function (form) {
    function sync() {
      const chosen = form.querySelector("input[name=preset]:checked");
      if (!chosen) {
        return;
      }
      const data = form.querySelector('[data-mail-preset="' + chosen.value + '"]').dataset;
      const host = form.querySelector("#mail-host");
      if (host.dataset.found !== undefined && host.value === host.dataset.found) {
        host.value = ""; // what an earlier preset found is not this preset's host
      }
      host.placeholder = data.host;
      form.querySelector("#mail-port").placeholder = data.port;
      form.querySelectorAll("[data-preset-help]").forEach(function (help) {
        help.hidden = help.dataset.presetHelp !== chosen.value;
      });
      form.querySelectorAll("[data-preset-missing]").forEach(function (missing) {
        missing.hidden = true;
      });
      // A service on this computer (CON-013): ask where it answers, then fill in the host.
      if (data.find === "yes") {
        const preset = chosen.value;
        fetch("/mailboxes/find-host?preset=" + encodeURIComponent(preset), {
          headers: { Accept: "application/json" },
        })
          .then(function (response) {
            return response.ok ? response.json() : null;
          })
          .then(function (found) {
            const still = form.querySelector("input[name=preset]:checked");
            if (!found || !still || still.value !== preset) {
              return;
            }
            if (!host.value) {
              host.value = found.host;
              host.dataset.found = found.host;
            }
            const missing = form.querySelector('[data-preset-missing="' + preset + '"]');
            if (missing) {
              missing.hidden = Boolean(found.host);
            }
          })
          .catch(function () {});
      }
    }
    form.querySelectorAll("input[name=preset]").forEach(function (radio) {
      radio.addEventListener("change", sync);
    });
    sync();
  });

  // ── AI task settings (LLM-007.c, LLM-016) ───────────────────────────────
  // On a task, "Use defaults" hides its own choice of where it may run. On the defaults,
  // "If names can't be hidden first" shows only while names are hidden first.
  document.querySelectorAll("form.policy-form").forEach(function (form) {
    function update() {
      const use = form.querySelector("[data-use-defaults]");
      form.querySelectorAll("[data-own]").forEach(function (own) {
        own.hidden = Boolean(use && use.checked);
      });
      form.querySelectorAll("[data-show-if]").forEach(function (field) {
        const checked = form.querySelector('input[name="' + field.dataset.showIf + '"]:checked');
        field.hidden = !(checked && checked.value === "on");
      });
    }
    form.addEventListener("change", update);
    update();
  });

  // ── Toasts and menus ─────────────────────────────────────────────────────
  document.querySelectorAll("[data-dismiss]").forEach(function (button) {
    button.addEventListener("click", function () {
      const toast = button.closest(".toast-x");
      if (toast) {
        toast.remove();
      }
    });
  });
  document.addEventListener("click", function (event) {
    document.querySelectorAll("details.dropdown[open]").forEach(function (menu) {
      if (!menu.contains(event.target)) {
        menu.removeAttribute("open");
      }
    });
  });

  // ── Links to a setting inside a closed section open that section ────────
  function revealTarget() {
    const id = decodeURIComponent(location.hash.slice(1));
    const target = id && document.getElementById(id);
    if (!target) {
      return;
    }
    let node = target.parentElement;
    while (node) {
      if (node.tagName === "DETAILS") {
        node.open = true;
      }
      node = node.parentElement;
    }
    target.scrollIntoView({ block: "start" });
  }
  window.addEventListener("hashchange", revealTarget);
  revealTarget();

  // ── Save on change (UIX-016): a level saves when it changes; without scripts each row keeps Save ──
  document.querySelectorAll("form[data-autosave]").forEach(function (form) {
    form.querySelectorAll("[data-autosave-button]").forEach(function (button) {
      button.hidden = true;
    });
    form.addEventListener("change", function () {
      form.requestSubmit();
    });
  });
})();
