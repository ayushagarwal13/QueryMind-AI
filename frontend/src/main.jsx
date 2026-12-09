import React from "react";
import { createRoot } from "react-dom/client";

import App from "./App.jsx";

// Global design system and login
import "./styles.css";

// Dashboard layout
import "./dashboard.css";

// Dashboard analytics
import "./analytics.css";

// Query results
import "./results.css";

// Natural-language query workspace
import "./query.css";

// Query history
import "./history.css";

// Settings page
import "./settings.css";


createRoot(document.getElementById("root")).render(
    <React.StrictMode>
        <App />
    </React.StrictMode>
);