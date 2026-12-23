import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./ui/base.css";
import { App } from "./app/App";
import { followColors } from "./app/phoneApp";

const root = document.getElementById("root");
if (root) {
  followColors();
  createRoot(root).render(
    <StrictMode>
      <App />
    </StrictMode>,
  );
}
