// Before the page paints: if the chat panel was open on the last page, keep room for it
// (CHT-008). chat.js does the rest once the page has loaded.
"use strict";
try {
  const saved = JSON.parse(sessionStorage.getItem("autodo.chat") || "{}");
  if (saved.open) {
    document.documentElement.classList.add("chat-open");
  }
} catch (e) {
  // No storage: the panel starts closed.
}
