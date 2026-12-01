// ANCHOR: frontend.main
// PURPOSE: Application entry point
// Dependencies: React, ReactDOM
// CRITICAL: Setup providers and rendering

import React from "react";
import ReactDOM from "react-dom/client";
import { App } from "./App";
import "./index.css";

const root = ReactDOM.createRoot(
  document.getElementById("root") as HTMLElement
);

root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);