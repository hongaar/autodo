// The chat (CHT-008 to CHT-014), in the side panel or on the conversations page. The panel stays
// open across pages; both open conversations, follow answers over server-sent events and let the
// user stop them. Without JavaScript the Chat button leads to the conversations page, whose form
// works on its own.
"use strict";

(function () {
  const TEXTS = JSON.parse((document.querySelector("meta[name=autodo-texts]") || {}).content || "{}");
  // A text in the page's language (LNG-002); fields such as {name} are filled in.
  function T(key, fields) {
    let s = TEXTS[key] || key;
    for (const k in fields || {}) s = s.split("{" + k + "}").join(fields[k]);
    return s;
  }
  const root = document.documentElement;
  const panel = document.getElementById("chat-panel");
  const toggle = document.querySelector("[data-chat-toggle]");
  const workspace = document.querySelector("[data-chat-workspace]");
  const KEY = "autodo.chat";
  const JSON_HEADERS = { Accept: "application/json" };

  let stored = { open: false, conversation: null, scope: null };
  try {
    stored = Object.assign(stored, JSON.parse(sessionStorage.getItem(KEY) || "{}"));
  } catch (e) {
    // Keep the defaults.
  }

  function save() {
    try {
      sessionStorage.setItem(KEY, JSON.stringify(stored));
    } catch (e) {
      // Not saved: the panel starts closed on the next page.
    }
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) {
      node.className = cls;
    }
    if (text !== undefined) {
      node.textContent = text;
    }
    return node;
  }

  function icon(name) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", "icon");
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS(ns, "use");
    use.setAttribute("href", "/static/icons.svg#" + name);
    svg.appendChild(use);
    return svg;
  }

  function shortTitle(text) {
    return text.length > 60 ? text.slice(0, 60) + "…" : text;
  }

  function menu(button, open) {
    button.setAttribute("aria-expanded", open ? "true" : "false");
    document.getElementById(button.getAttribute("aria-controls")).hidden = !open;
  }

  // Clicking elsewhere closes an open scope or model menu.
  document.addEventListener("click", function (event) {
    document.querySelectorAll("[data-chat-menu-button][aria-expanded=true]").forEach(function (b) {
      if (!b.parentElement.contains(event.target)) {
        menu(b, false);
      }
    });
  });

  // ── one chat body in a host element ──────────────────────────────────────
  // host.state: {conversation, scope}; host.scope(): the page's scope; host.loaded(fragment) after
  // the body (re)loads; host.started(id, text) once a new chat has its conversation.
  function Chat(main, host) {
    const state = host.state;
    let source = null;

    function q(selector) {
      return main.querySelector(selector);
    }

    function load() {
      stopListening();
      const params = new URLSearchParams();
      if (state.conversation) {
        params.set("conversation", state.conversation);
      }
      params.set("scope", state.conversation ? "" : state.scope || host.scope());
      return fetch("/chat/panel?" + params.toString(), { credentials: "same-origin" })
        .then(function (r) { return r.text(); })
        .then(function (html) {
          // Keep the input's focus and draft across the reload, e.g. when an answer ends.
          const before = q("[data-chat-text]");
          const focused = main.contains(document.activeElement);
          const draft = before ? before.value : "";
          main.innerHTML = html;
          adopt();
          const after = q("[data-chat-text]");
          if (focused && after && draft && !after.value) {
            after.value = draft;
          }
          if (focused) {
            focus();
          }
        });
    }

    // Wire a body that is in place, whether just loaded or rendered with the page.
    function adopt() {
      const fragment = q("[data-chat-fragment]");
      if (state.conversation && !fragment.dataset.conversation) {
        state.conversation = null; // gone, or someone else's
      }
      host.loaded(fragment);
      wire();
      scrollDown();
      if (fragment.hasAttribute("data-answering") && state.conversation) {
        listen(state.conversation);
      }
    }

    function focus() {
      const text = q("[data-chat-text]");
      if (text) {
        text.focus();
      }
    }

    function scrollDown() {
      const log = q("[data-chat-log]");
      if (log) {
        log.scrollTop = log.scrollHeight;
      }
    }

    // ── answers (CHT-004, CHT-010, CHT-011) ────────────────────────────────
    function busy(on) {
      const send = q("[data-chat-send]");
      const stop = q("[data-chat-stop]");
      if (send && stop) {
        send.hidden = on;
        stop.hidden = !on;
      }
    }

    function live() {
      return q("[data-chat-live]");
    }

    function progress(text, spinning) {
      const area = live();
      if (!area) {
        return;
      }
      let line = area.querySelector("[data-chat-progress]");
      if (!line) {
        line = el("p", "chat-progress");
        line.setAttribute("data-chat-progress", "");
        area.appendChild(line);
      }
      line.textContent = "";
      if (spinning) {
        line.appendChild(icon("loader-circle"));
      }
      line.appendChild(document.createTextNode(text));
    }

    function step(data) {
      const area = live();
      let list = area.querySelector("[data-chat-live-steps]");
      if (!list) {
        list = el("ul", "chat-step-list");
        list.setAttribute("data-chat-live-steps", "");
        area.insertBefore(list, area.firstChild);
      }
      const item = el("li", "", (data.label || data.tool) + ": " + (data.summary || data.state || ""));
      item.setAttribute("data-chat-step", data.tool);
      if (data.action_id) {
        item.appendChild(document.createTextNode(" · "));
        const a = el("a", "", T("chat.review"));
        a.href = "/actions/" + data.action_id;
        item.appendChild(a);
      }
      list.appendChild(item);
      scrollDown();
    }

    function stopListening() {
      if (source) {
        source.close();
        source = null;
      }
    }

    function listen(conversation) {
      stopListening();
      busy(true);
      progress(T("chat.thinking"), true);
      source = new EventSource("/chat/stream/" + conversation);
      const mine = source;
      source.addEventListener("model", function (event) {
        const data = JSON.parse(event.data);
        const where = data.local ? T("chat.on_this_computer") : T("chat.in_the_cloud");
        const fields = { name: data.name, where: where };
        progress(data.escalated ? T("chat.asking_larger", fields) : T("chat.thinking_with", fields), true);
      });
      source.addEventListener("redacting", function (event) {
        const data = JSON.parse(event.data);
        progress(T("chat.hiding_names", { name: data.name }), true);
      });
      source.addEventListener("tool", function (event) {
        step(JSON.parse(event.data));
        progress(T("chat.working"), true);
      });
      source.addEventListener("error", function (event) {
        if (event.data) {
          progress(JSON.parse(event.data).text, false);
        }
      });
      source.addEventListener("end", function () {
        if (source === mine) {
          stopListening();
          busy(false);
          if (state.conversation === conversation) {
            load();
          }
        }
      });
    }

    function send(text) {
      const form = q("[data-chat-form]");
      const body = new URLSearchParams(new FormData(form));
      body.set("text", text);
      const empty = q("[data-chat-empty]");
      if (empty) {
        empty.remove();
      }
      const bubble = el("div", "chat-bubble", text);
      const item = el("div", "chat-msg");
      item.setAttribute("data-role", "user");
      item.appendChild(bubble);
      live().before(item);
      scrollDown();
      busy(true);
      return fetch("/chat/messages", {
        method: "POST",
        body: body,
        credentials: "same-origin",
        headers: JSON_HEADERS,
      })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          if (data.error) {
            progress(data.error, false);
            busy(false);
            return;
          }
          const first = !state.conversation;
          state.conversation = String(data.conversation);
          if (first) {
            const hidden = el("input");
            hidden.type = "hidden";
            hidden.name = "conversation_id";
            hidden.value = state.conversation;
            form.appendChild(hidden);
            host.started(state.conversation, text);
          }
          listen(state.conversation);
        })
        .catch(function () {
          progress(T("chat.not_sent"), false);
          busy(false);
        });
    }

    // ── wiring the loaded body (CHT-012 to CHT-014) ────────────────────────
    function grow(text) {
      text.style.height = "auto";
      const line = parseFloat(getComputedStyle(text).lineHeight) || 20;
      text.style.height = Math.min(text.scrollHeight, line * 8 + 16) + "px";
    }

    function wire() {
      const form = q("[data-chat-form]");
      const text = q("[data-chat-text]");
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        const value = text.value.trim();
        if (!value || !q("[data-chat-stop]").hidden) {
          return;
        }
        text.value = "";
        grow(text);
        send(value);
      });
      text.addEventListener("keydown", function (event) {
        if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
          event.preventDefault();
          form.requestSubmit();
        }
      });
      text.addEventListener("input", function () { grow(text); });

      q("[data-chat-stop]").addEventListener("click", function () {
        if (state.conversation) {
          fetch("/chat/stop/" + state.conversation, {
            method: "POST",
            credentials: "same-origin",
            headers: JSON_HEADERS,
          });
          progress(T("chat.stopping"), true);
        }
      });

      main.querySelectorAll("[data-chat-menu-button]").forEach(function (button) {
        button.addEventListener("click", function () {
          menu(button, button.getAttribute("aria-expanded") !== "true");
        });
      });

      main.querySelectorAll("[data-chat-suggest]").forEach(function (button) {
        button.addEventListener("click", function () { send(button.dataset.chatSuggest); });
      });

      main.querySelectorAll("[data-scope-id]").forEach(function (button) {
        button.addEventListener("click", function () {
          if (state.conversation) {
            host.newChat(button.dataset.scopeId); // a started conversation keeps its scope (CHT-013)
          } else {
            state.scope = button.dataset.scopeId;
            load();
          }
        });
      });

      main.querySelectorAll("[data-model-id]").forEach(function (button) {
        button.addEventListener("click", function () {
          const value = button.dataset.modelId;
          if (!state.conversation) {
            const name = button.firstChild.textContent.trim();
            const chip = q("[data-chat-model] [data-chat-menu-button]");
            q("[data-chat-model-value]").value = value;
            chip.querySelector("span").textContent = name;
            chip.setAttribute("aria-label", T("chat.model", { name: name }));
            main.querySelectorAll("[data-model-id]").forEach(function (b) {
              b.setAttribute("aria-pressed", b === button ? "true" : "false");
            });
            menu(chip, false);
            return;
          }
          const body = new URLSearchParams({ model_id: value });
          fetch("/conversations/" + state.conversation + "/model", {
            method: "POST",
            body: body,
            credentials: "same-origin",
            headers: JSON_HEADERS,
          }).then(load);
        });
      });

      // Votes, Send again and Switch to Auto post in the background, then the body reloads.
      main.querySelectorAll("form[data-chat-action]").forEach(function (action) {
        action.addEventListener("submit", function (event) {
          event.preventDefault();
          fetch(action.action, {
            method: "POST",
            body: new URLSearchParams(new FormData(action)),
            credentials: "same-origin",
            headers: JSON_HEADERS,
          }).then(load);
        });
      });

      main.querySelectorAll("[data-chat-copy]").forEach(function (button) {
        button.addEventListener("click", function () {
          if (navigator.clipboard) {
            navigator.clipboard.writeText(button.dataset.chatCopy);
          }
        });
      });

      grow(text);
    }

    return { load: load, adopt: adopt, focus: focus, stopListening: stopListening };
  }

  // A conversation list kept up to date from /chat/history (CHT-009).
  function History(list, search, onPage) {
    let searching = null;
    function load() {
      const params = new URLSearchParams({ q: search.value });
      if (onPage) {
        params.set("page", "1");
      }
      return fetch("/chat/history?" + params.toString(), { credentials: "same-origin" })
        .then(function (r) { return r.text(); })
        .then(function (html) { list.innerHTML = html; });
    }
    search.addEventListener("input", function () {
      clearTimeout(searching);
      searching = setTimeout(load, 150);
    });
    return { load: load };
  }

  // Forms whose answer is a conversation (answering a question, the interview) open it in the chat.
  function onOpenForms(open) {
    document.addEventListener("submit", function (event) {
      const form = event.target.closest("form[data-chat-open-form]");
      if (!form) {
        return;
      }
      event.preventDefault();
      fetch(form.action, { method: "POST", body: new FormData(form), credentials: "same-origin" })
        .then(function (r) {
          const found = /\/conversations\/(\d+)/.exec(new URL(r.url).pathname);
          if (found) {
            form.reset();
            open(found[1]);
          } else {
            window.location.href = r.url;
          }
        });
    });
  }

  // Links to a conversation open it in the chat; modified clicks open the page (CHT-009).
  function onOpenLinks(open) {
    document.addEventListener("click", function (event) {
      const link = event.target.closest("a[data-chat-open]");
      if (!link || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
        return;
      }
      event.preventDefault();
      open(link.dataset.chatOpen);
    });
  }

  // ── the conversations page: the list beside one conversation ─────────────
  if (workspace) {
    const main = workspace.querySelector("[data-chat-main]");
    const list = workspace.querySelector("[data-chat-history-list]");
    const heading = document.querySelector("[data-chat-heading]");
    const recent = History(list, workspace.querySelector("[data-chat-search]"), true);
    const state = { conversation: workspace.dataset.conversation || null, scope: null };

    function mark() {
      list.querySelectorAll("[data-history] > a").forEach(function (a) {
        if (a.dataset.chatOpen === state.conversation) {
          a.setAttribute("aria-current", "page");
        } else {
          a.removeAttribute("aria-current");
        }
      });
    }

    function titled(text) {
      heading.textContent = text;
      document.title = text + " · autodo";
    }

    function url() {
      return state.conversation ? "/conversations/" + state.conversation : "/conversations";
    }

    // The panel picks up where the page left off.
    function remember() {
      stored.conversation = state.conversation;
      save();
    }

    let chat = null;
    function go(conversation, push) {
      state.conversation = conversation;
      if (push && url() !== window.location.pathname) {
        history.pushState(null, "", url());
      }
      remember();
      mark();
      return chat.load();
    }

    chat = Chat(main, {
      state: state,
      scope: function () { return ""; },
      loaded: function (fragment) {
        titled(fragment.dataset.title);
        mark();
      },
      started: function (id, text) {
        history.replaceState(null, "", url());
        remember();
        titled(shortTitle(text));
        recent.load().then(mark);
      },
      newChat: function (scope) {
        state.scope = scope || null;
        go(null, true).then(chat.focus);
      },
    });

    workspace.querySelector("[data-chat-new]").addEventListener("click", function (event) {
      if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
        return;
      }
      event.preventDefault();
      state.scope = null;
      go(null, true).then(chat.focus);
    });
    onOpenLinks(function (id) { go(String(id), true); });
    onOpenForms(function (id) { recent.load().then(function () { go(String(id), true); }); });
    window.addEventListener("popstate", function () {
      const found = /^\/conversations\/(\d+)/.exec(window.location.pathname);
      go(found ? found[1] : null, false);
    });

    remember();
    chat.adopt();
    if (!state.conversation) {
      chat.focus();
    }
    return;
  }

  // ── the side panel (CHT-008) ─────────────────────────────────────────────
  if (!panel || !toggle) {
    return;
  }
  const main = panel.querySelector("[data-chat-main]");
  const title = panel.querySelector("[data-chat-title]");
  const pageLink = panel.querySelector("[data-chat-page]");
  const historyBox = panel.querySelector("[data-chat-history]");
  const historyToggle = panel.querySelector("[data-chat-history-toggle]");
  const search = panel.querySelector("[data-chat-search]");
  const recent = History(panel.querySelector("[data-chat-history-list]"), search, false);

  function pageHref() {
    return stored.conversation ? "/conversations/" + stored.conversation : "/conversations";
  }

  const chat = Chat(main, {
    state: stored,
    scope: function () { return panel.dataset.scope || ""; },
    loaded: function (fragment) {
      save();
      title.textContent = fragment.dataset.title;
      pageLink.href = pageHref();
    },
    started: function (id, text) {
      save();
      pageLink.href = pageHref();
      title.textContent = shortTitle(text);
    },
    newChat: function (scope) { newChat(scope); },
  });

  function show(focus) {
    stored.open = true;
    save();
    root.classList.add("chat-open");
    panel.hidden = false;
    toggle.setAttribute("aria-expanded", "true");
    const loaded = main.firstElementChild ? Promise.resolve() : chat.load();
    loaded.then(function () {
      if (focus) {
        chat.focus();
      }
    });
  }

  function hide() {
    stored.open = false;
    save();
    root.classList.remove("chat-open");
    panel.hidden = true;
    toggle.setAttribute("aria-expanded", "false");
    closeHistory();
    toggle.focus();
  }

  function openConversation(id) {
    stored.conversation = String(id);
    save();
    closeHistory();
    main.innerHTML = "";
    show(true);
  }

  function newChat(scope) {
    stored.conversation = null;
    stored.scope = scope || stored.scope || null;
    save();
    closeHistory();
    main.innerHTML = "";
    chat.load().then(chat.focus);
  }

  function closeHistory() {
    historyBox.hidden = true;
    historyToggle.setAttribute("aria-expanded", "false");
  }

  toggle.addEventListener("click", function (event) {
    event.preventDefault();
    if (panel.hidden) {
      show(true);
    } else {
      hide();
    }
  });
  panel.querySelector("[data-chat-close]").addEventListener("click", hide);
  panel.querySelector("[data-chat-new]").addEventListener("click", function () {
    stored.scope = null;
    newChat(panel.dataset.scope || "");
  });
  // Opening the conversation as a page closes the panel: the page shows it instead.
  pageLink.addEventListener("click", function () {
    stored.open = false;
    save();
  });
  historyToggle.addEventListener("click", function () {
    if (historyBox.hidden) {
      historyBox.hidden = false;
      historyToggle.setAttribute("aria-expanded", "true");
      recent.load().then(function () { search.focus(); });
    } else {
      closeHistory();
    }
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "." && (event.ctrlKey || event.metaKey) && !event.altKey) {
      event.preventDefault();
      if (panel.hidden) {
        show(true);
      } else {
        hide();
      }
    } else if (event.key === "Escape" && !panel.hidden && panel.contains(document.activeElement)) {
      const open = panel.querySelector("[data-chat-menu-button][aria-expanded=true]");
      if (open) {
        menu(open, false);
        open.focus();
      } else if (!historyBox.hidden) {
        closeHistory();
        historyToggle.focus();
      } else {
        hide();
      }
    }
  });
  onOpenLinks(openConversation);
  onOpenForms(openConversation);

  if (stored.open) {
    show(false);
  } else {
    root.classList.remove("chat-open");
  }
})();
