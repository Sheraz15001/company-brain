import React, { useEffect, useMemo, useRef, useState } from "react";
import "../AIstyle.css";

const API_URL = "http://localhost:8000/ask";
const STORAGE_KEY = "company-brain-conversations";

const welcomeMessage = {
  id: "welcome",
  role: "assistant",
  text: "Hello. I am your Company Brain. Ask me about sales, logistics, inventory or operations.",
  time: new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  }),
};

const suggestedQuestions = [
  "Which customers experienced the most delayed deliveries?",
  "Which products are below their reorder level?",
  "What is our latest invoiced revenue?",
  "Summarise the main business risks.",
];

function createId() {
  if (window.crypto?.randomUUID) {
    return window.crypto.randomUUID();
  }

  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

function createConversation() {
  return {
    id: createId(),
    title: "New chat",
    messages: [
      {
        ...welcomeMessage,
        id: createId(),
        time: new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      },
    ],
  };
}

function loadConversations() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);

    if (saved) {
      const parsed = JSON.parse(saved);

      if (Array.isArray(parsed) && parsed.length > 0) {
        return parsed;
      }
    }

    // Converts the old single-message-history format
    const oldHistory = localStorage.getItem(
      "company-brain-chat-history"
    );

    if (oldHistory) {
      const parsedOldHistory = JSON.parse(oldHistory);

      if (Array.isArray(parsedOldHistory)) {
        return [
          {
            id: createId(),
            title: "Previous conversation",
            messages: parsedOldHistory.map((message) => ({
              ...message,
              id: createId(),
            })),
          },
        ];
      }
    }
  } catch {
    console.warn("Could not load saved chat history.");
  }

  return [createConversation()];
}

export default function AIChatbot() {
  const [conversations, setConversations] = useState(
    loadConversations
  );

  const [activeConversationId, setActiveConversationId] =
    useState(() => {
      const loaded = loadConversations();
      return loaded[0]?.id;
    });

  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);

  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  const activeConversation = useMemo(() => {
    return (
      conversations.find(
        (conversation) =>
          conversation.id === activeConversationId
      ) || conversations[0]
    );
  }, [conversations, activeConversationId]);

  const messages = activeConversation?.messages || [];

  useEffect(() => {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify(conversations)
    );
  }, [conversations]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading]);

  function updateActiveConversation(callback) {
    setConversations((previous) =>
      previous.map((conversation) => {
        if (conversation.id !== activeConversationId) {
          return conversation;
        }

        return callback(conversation);
      })
    );
  }

  function createNewChat() {
    const newConversation = createConversation();

    setConversations((previous) => [
      newConversation,
      ...previous,
    ]);

    setActiveConversationId(newConversation.id);
    setQuestion("");
  }

  function selectConversation(id) {
    setActiveConversationId(id);
    setQuestion("");
  }

  function clearCurrentChat() {
    updateActiveConversation((conversation) => ({
      ...conversation,
      title: "New chat",
      messages: [
        {
          ...welcomeMessage,
          id: createId(),
          time: new Date().toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
          }),
        },
      ],
    }));
  }

  async function sendQuestion(text = question) {
    const trimmedQuestion = text.trim();

    if (!trimmedQuestion || loading || !activeConversation) {
      return;
    }

    const userMessage = {
      id: createId(),
      role: "user",
      text: trimmedQuestion,
      time: new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      }),
    };

    updateActiveConversation((conversation) => ({
      ...conversation,
      title:
        conversation.title === "New chat"
          ? trimmedQuestion.slice(0, 38)
          : conversation.title,
      messages: [...conversation.messages, userMessage],
    }));

    setQuestion("");
    setLoading(true);

    try {
      const response = await fetch(API_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: trimmedQuestion,
        }),
      });

      let result;

      try {
        result = await response.json();
      } catch {
        throw new Error(
          "The backend returned an invalid response."
        );
      }

      if (!response.ok) {
        throw new Error(
          result.detail || `Backend error: ${response.status}`
        );
      }

      const assistantMessage = {
        id: createId(),
        role: "assistant",
        text:
          result.answer ||
          "I could not generate an answer from the company data.",
        time: new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      };

      updateActiveConversation((conversation) => ({
        ...conversation,
        messages: [
          ...conversation.messages,
          assistantMessage,
        ],
      }));
    } catch (error) {
      const errorMessage = {
        id: createId(),
        role: "assistant",
        error: true,
        text:
          error.message ||
          "Unable to connect to the Company Brain backend.",
        time: new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      };

      updateActiveConversation((conversation) => ({
        ...conversation,
        messages: [
          ...conversation.messages,
          errorMessage,
        ],
      }));
    } finally {
      setLoading(false);

      setTimeout(() => {
        textareaRef.current?.focus();
      }, 100);
    }
  }

  function handleKeyDown(event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendQuestion();
    }
  }

  function handleTextareaChange(event) {
    setQuestion(event.target.value);

    event.target.style.height = "auto";
    event.target.style.height = `${Math.min(
      event.target.scrollHeight,
      150
    )}px`;
  }

  const onlyWelcomeMessage =
    messages.length === 1 && messages[0].role === "assistant";

  return (
    <div className="chatgpt-page">
      <aside className="chatgpt-sidebar">
        <div className="chatgpt-sidebar-header">
          <div className="chatgpt-logo">CB</div>

          <div className="chatgpt-brand">
            Company Brain
          </div>
        </div>

        <button
          type="button"
          className="new-chat-button"
          onClick={createNewChat}
        >
          <i className="pi pi-plus"></i>
          <span>New chat</span>
        </button>

        <p className="chat-history-label">
          Conversations
        </p>

        <div className="chat-history-list">
          {conversations.map((conversation) => (
            <button
              key={conversation.id}
              type="button"
              className={`chat-history-item ${
                conversation.id === activeConversationId
                  ? "active"
                  : ""
              }`}
              onClick={() =>
                selectConversation(conversation.id)
              }
              title={conversation.title}
            >
              <i className="pi pi-comment"></i>{" "}
              {conversation.title}
            </button>
          ))}
        </div>

        <div className="chat-sidebar-footer">
          <i className="pi pi-lock"></i>
          Local company data stays inside your system.
        </div>
      </aside>

      <section className="chatgpt-main">
        <header className="chatgpt-header">
          <div className="chatgpt-header-title">
            <div>
              <h1>Ask Company Brain</h1>
              <p>
                Ask questions about your company data
              </p>
            </div>
          </div>

          <div className="ai-status">
            <span className="ai-status-dot"></span>
            Local AI connected
          </div>
        </header>

        <div className="chatgpt-messages">
          {onlyWelcomeMessage && (
            <div className="chatgpt-welcome">
              <div className="chatgpt-welcome-icon">
                <i className="pi pi-sparkles"></i>
              </div>

              <h2>How can I help you?</h2>

              <p>
                Ask about sales, logistics, inventory,
                delivery performance or business risks.
              </p>

              <div className="chatgpt-suggestions">
                {suggestedQuestions.map((suggestion) => (
                  <button
                    type="button"
                    key={suggestion}
                    className="chatgpt-suggestion"
                    onClick={() => sendQuestion(suggestion)}
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          )}

          {!onlyWelcomeMessage &&
            messages.map((message) => (
              <div
                key={message.id}
                className={`chatgpt-message ${message.role}`}
              >
                <div className="chatgpt-avatar">
                  {message.role === "user" ? (
                    "You"
                  ) : (
                    <i className="pi pi-sparkles"></i>
                  )}
                </div>

                <div className="chatgpt-message-content">
                  <span className="chatgpt-message-name">
                    {message.role === "user"
                      ? "You"
                      : "Company Brain"}
                  </span>

                  <div
                    className={`chatgpt-message-bubble ${
                      message.error
                        ? "chatgpt-error"
                        : ""
                    }`}
                  >
                    {message.text}
                  </div>

                  <span className="chatgpt-message-time">
                    {message.time}
                  </span>
                </div>
              </div>
            ))}

          {loading && (
            <div className="chatgpt-message assistant">
              <div className="chatgpt-avatar">
                <i className="pi pi-sparkles"></i>
              </div>

              <div className="chatgpt-message-content">
                <span className="chatgpt-message-name">
                  Company Brain
                </span>

                <div className="chatgpt-thinking">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef}></div>
        </div>

        <div className="chatgpt-composer-wrapper">
          <div className="chatgpt-composer">
            <textarea
              ref={textareaRef}
              value={question}
              onChange={handleTextareaChange}
              onKeyDown={handleKeyDown}
              className="chatgpt-textarea"
              placeholder="Message Company Brain..."
              rows={1}
              disabled={loading}
            />

            <button
              type="button"
              className="chatgpt-send-button p-button p-component"
              onClick={() => sendQuestion()}
              disabled={!question.trim() || loading}
              title="Send message"
            >
              <i
                className={
                  loading
                    ? "pi pi-spin pi-spinner"
                    : "pi pi-arrow-up"
                }
              ></i>
            </button>
          </div>

          <div className="chatgpt-input-hint">
            Enter to send · Shift + Enter for a new line ·{" "}
            <button
              type="button"
              onClick={clearCurrentChat}
              style={{
                border: 0,
                padding: 0,
                color: "#64748b",
                background: "transparent",
                cursor: "pointer",
              }}
            >
              Clear chat
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}