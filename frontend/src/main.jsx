  import React, { useState } from "react";
  import { createRoot } from "react-dom/client";
  import { Menubar } from "primereact/menubar";

  import "primereact/resources/themes/lara-light-blue/theme.css";
  import "primereact/resources/primereact.min.css";
  import "primeicons/primeicons.css";

  import "./styles.css";

  import Home from "./pages/Home";
  import Sales from "./pages/Sales";
  import Manufacturing from "./pages/Manufacturing";
  import Logistics from "./pages/Logistics";
  import AIChatbot from "./components/AIChatbot";

  function App() {
    const [page, setPage] = useState("Home");

    const menuItems = [
      {
        label: "Home",
        icon: "pi pi-home",
        command: () => setPage("Home"),
      },
      {
        label: "Sales",
        icon: "pi pi-chart-line",
        command: () => setPage("Sales"),
      },
      {
        label: "Manufacturing",
        icon: "pi pi-cog",
        command: () => setPage("Manufacturing"),
      },
      {
        label: "Logistics",
        icon: "pi pi-truck",
        command: () => setPage("Logistics"),
      },
    ];

    const startContent = (
      <div className="brand">
        <span className="brand-mark">CB</span>
        <span>Company Brain</span>
      </div>
    );

    function renderPage() {
      if (page === "Sales") {
        return <Sales />;
      }

      if (page === "Manufacturing") {
        return <Manufacturing />;
      }

      if (page === "Logistics") {
        return <Logistics />;
      }

      return <Home />;
    }

    return (
      <div className="app-shell">
        <Menubar
          model={menuItems}
          start={startContent}
          className="top-navigation"
        />

        <div className="workspace-layout">
          <main className="main-content">
            <div className="page-switcher">
              <span className="current-page">
                {page} Intelligence
              </span>

              <span className="connection-status">
                <span className="status-pulse"></span>
                Local AI connected
              </span>
            </div>

            {renderPage()}
          </main>

          <aside className="company-chat-panel">
            <AIChatbot />
          </aside>
        </div>
      </div>
    );
  }

  createRoot(document.getElementById("root")).render(
    <React.StrictMode>
      <App />
    </React.StrictMode>
  );