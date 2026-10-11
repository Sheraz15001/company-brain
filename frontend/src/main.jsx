import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Menubar } from "primereact/menubar";
import { Button } from "primereact/button";
import { InputTextarea } from "primereact/inputtextarea";
import { Card } from "primereact/card";

import "primereact/resources/themes/lara-light-blue/theme.css";
import "primereact/resources/primereact.min.css";
import "primeicons/primeicons.css";
import "./styles.css";

import Home from "./pages/Home";
import Sales from "./pages/Sales";
import Manufacturing from "./pages/Manufacturing";
import Logistics from "./pages/Logistics";

const API_URL = "http://localhost:8000";
const HISTORY_KEY = "company-brain-chat-history";

function App() {
  const [page, setPage] = useState("Home");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState(() => {
    const savedHistory = localStorage.getItem(HISTORY_KEY);

    if (savedHistory) {
      return JSON.parse(savedHistory);
    }

    return [
      {
        role: "assistant",
        text: "Hello. I am your Company Brain. Ask me about sales, logistics, inventory or operations.",
        time: new Date().toLocaleTimeString(),
      },
    ];
  });

  const [loading, setLoading] = useState(false);

  useEffect(() => {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(messages));
  }, [messages]);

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

  async function askCompanyBrain() {
    const trimmedQuestion = question.trim();

    if (!trimmedQuestion || loading) {
      return;
    }

    const userMessage = {
      role: "user",
      text: trimmedQuestion,
      time: new Date().toLocaleTimeString(),
    };

    setMessages((previous) => [...previous, userMessage]);
    setQuestion("");
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/ask`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: trimmedQuestion,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Backend error");
      }

      const assistantMessage = {
        role: "assistant",
        text: data.answer || "No answer received.",
        time: new Date().toLocaleTimeString(),
      };

      setMessages((previous) => [
        ...previous,
        assistantMessage,
      ]);
    } catch (error) {
      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          text: `Unable to get an answer. ${error.message}`,
          time: new Date().toLocaleTimeString(),
          error: true,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleKeyDown(event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      askCompanyBrain();
    }
  }

  function clearHistory() {
    const welcomeMessage = {
      role: "assistant",
      text: "Chat history cleared. How can I help you?",
      time: new Date().toLocaleTimeString(),
    };

    setMessages([welcomeMessage]);
  }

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
          <div className="chat-header">
            <div className="chat-title">
              <div className="chat-avatar">
                <i className="pi pi-sparkles"></i>
              </div>

              <div>
                <h2>Ask Company Brain</h2>
                <span>Private local intelligence</span>
              </div>
            </div>

            <Button
              icon="pi pi-trash"
              text
              rounded
              severity="secondary"
              onClick={clearHistory}
              tooltip="Clear history"
              tooltipOptions={{ position: "left" }}
            />
          </div>

          <div className="chat-info">
            <i className="pi pi-lock"></i>
            <span>
              Answers use your local company data and Ollama.
            </span>
          </div>

          <div className="chat-messages">
            {messages.map((message, index) => (
              <div
                key={`${message.time}-${index}`}
                className={`chat-message-row ${message.role}`}
              >
                <div
                  className={`chat-bubble ${
                    message.error ? "chat-error" : ""
                  }`}
                >
                  <div className="chat-bubble-text">
                    {message.text}
                  </div>

                  <span className="chat-time">
                    {message.time}
                  </span>
                </div>
              </div>
            ))}

            {loading && (
              <div className="chat-message-row assistant">
                <div className="chat-bubble thinking-bubble">
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                  <span className="thinking-text">
                    Analysing your company data...
                  </span>
                </div>
              </div>
            )}
          </div>

          <div className="suggested-questions">
            <small>Try asking</small>

            <button
              onClick={() =>
                setQuestion(
                  "Which customers experienced the most delayed deliveries?"
                )
              }
            >
              Most delayed customers
            </button>

            <button
              onClick={() =>
                setQuestion(
                  "What are the main logistics problems in our data?"
                )
              }
            >
              Main logistics problems
            </button>

            <button
              onClick={() =>
                setQuestion(
                  "Which products are below their reorder level?"
                )
              }
            >
              Low-stock products
            </button>
          </div>

          <div className="chat-input-area">
            <InputTextarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={handleKeyDown}
              rows={3}
              autoResize
              placeholder="Ask about your company data..."
              disabled={loading}
            />

            <Button
              label={loading ? "Thinking..." : "Ask Brain"}
              icon={loading ? "pi pi-spin pi-spinner" : "pi pi-send"}
              onClick={askCompanyBrain}
              disabled={!question.trim() || loading}
              className="ask-button"
            />

            <small className="input-hint">
              Press Enter to send. Shift + Enter for a new line.
            </small>
          </div>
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