import { useCallback, useEffect, useRef, useState } from "react";
import { api, post } from "./api";
import type { Conversation, Doc, Health, Message, Source } from "./types";
import Icon from "./Icon";

const prompts = [
  "What is the annual learning allowance?",
  "When can an annual subscription be refunded?",
  "Who can invite new workspace members?",
];
const active = (m: Message) => ["queued", "answering"].includes(m.status);
const date = (value: string) =>
  new Date(value).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
  });
function Answer({
  message,
  onSource,
}: {
  message: Message;
  onSource: (source: Source) => void;
}) {
  return (
    <>
      {message.answer?.split("\n\n").map((paragraph, index) => (
        <p key={index}>
          {paragraph.split(/(\[\d+\])/).map((part, i) => {
            const match = part.match(/^\[(\d+)\]$/);
            const source = match
              ? message.sources.find((s) => s.citation === Number(match[1]))
              : null;
            return source ? (
              <button
                className="citation"
                key={i}
                onClick={() => onSource(source)}
                aria-label={"Open citation " + source.citation}
              >
                {source.citation}
              </button>
            ) : (
              <span key={i}>{part}</span>
            );
          })}
        </p>
      ))}
    </>
  );
}

export default function App() {
  const [docs, setDocs] = useState<Doc[]>([]),
    [selected, setSelected] = useState<string[]>([]),
    [health, setHealth] = useState<Health | null>(null),
    [conversations, setConversations] = useState<Conversation[]>([]),
    [messages, setMessages] = useState<Message[]>([]),
    [conversationId, setConversationId] = useState<string | null>(null),
    [question, setQuestion] = useState(""),
    [view, setView] = useState<"workspace" | "library" | "history">(
      "workspace",
    ),
    [mode, setMode] = useState<"quotes" | "local">("quotes"),
    [error, setError] = useState<string | null>(null),
    [notice, setNotice] = useState<string | null>(null),
    [busy, setBusy] = useState(false),
    [source, setSource] = useState<Source | null>(null),
    [pageText, setPageText] = useState<string | null>(null),
    [sourceError, setSourceError] = useState<string | null>(null),
    [search, setSearch] = useState("");
  const uploadRef = useRef<HTMLInputElement>(null),
    known = useRef(new Set<string>()),
    modeInitialized = useRef(false),
    questionRef = useRef<HTMLTextAreaElement>(null),
    sourceRequest = useRef(0);
  const readyDocs = docs.filter((d) => d.status === "ready");
  const pending = messages.find(active);
  const ready = health?.models.state === "ready";
  const refresh = useCallback(async () => {
    const [library, status, history] = await Promise.all([
      api<{ documents: Doc[] }>("/documents"),
      api<Health>("/health"),
      api<{ conversations: Conversation[] }>("/conversations"),
    ]);
    setDocs(library.documents);
    setHealth(status);
    setConversations(history.conversations);
    const newly = library.documents
      .filter((d) => d.status === "ready" && !known.current.has(d.id))
      .map((d) => d.id);
    const valid = new Set(
      library.documents.filter((d) => d.status === "ready").map((d) => d.id),
    );
    setSelected((previous) => [
      ...new Set([...previous.filter((id) => valid.has(id)), ...newly]),
    ]);
    for (const id of newly) known.current.add(id);
    if (status.models.state === "ready" && !modeInitialized.current) {
      modeInitialized.current = true;
      setMode(status.models.generator ? "local" : "quotes");
    }
  }, []);
  useEffect(() => {
    let alive = true;
    const run = () =>
      refresh().catch(() => {
        if (alive)
          setError(
            "Cannot reach the local workspace. Check that the server is running.",
          );
      });
    void run();
    const timer = setInterval(run, 1400);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [refresh]);
  useEffect(() => {
    if (!conversationId || !pending) return;
    let disposed = false;
    const poll = () =>
      api<{ messages: Message[] }>("/conversations/" + conversationId)
        .then((c) => {
          if (!disposed) setMessages(c.messages);
        })
        .catch(() => {
          if (!disposed)
            setError(
              "Could not refresh this answer. Check history before submitting again.",
            );
        });
    const timer = setInterval(poll, 650);
    return () => {
      disposed = true;
      clearInterval(timer);
    };
  }, [conversationId, Boolean(pending)]);
  async function seed() {
    setBusy(true);
    setError(null);
    try {
      await post("/demo");
      setNotice(
        "Three synthetic documents added. They will appear as soon as local indexing finishes.",
      );
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function upload(file: File) {
    setBusy(true);
    setError(null);
    try {
      if (file.size > 4 * 1024 * 1024)
        throw Error("Choose a file no larger than 4 MiB.");
      const data = new FormData();
      data.append("file", file);
      const result = await api<{ duplicate: boolean }>("/documents", {
        method: "POST",
        body: data,
      });
      setNotice(
        result.duplicate
          ? "This exact file is already in your library."
          : "Document uploaded. Local indexing is queued.",
      );
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
      if (uploadRef.current) uploadRef.current.value = "";
    }
  }
  async function ask(text = question) {
    if (!text.trim() || busy || pending || !selected.length) return;
    setBusy(true);
    setError(null);
    setSource(null);
    setView("workspace");
    try {
      const message = await post<Message>("/questions", {
        question: text.trim(),
        document_ids: selected,
        mode,
        conversation_id: conversationId,
      });
      setConversationId(message.conversation_id);
      setMessages((previous) => [...previous, message]);
      setQuestion("");
      await refresh();
    } catch (e) {
      setError(
        (e as Error).message +
          " Check history before repeating this submission.",
      );
    } finally {
      setBusy(false);
    }
  }
  async function openChat(id: string) {
    setError(null);
    try {
      const chat = await api<{ messages: Message[] }>("/conversations/" + id);
      setConversationId(id);
      setMessages(chat.messages);
      setSource(null);
      setView("workspace");
    } catch (e) {
      setError((e as Error).message);
    }
  }
  function fresh() {
    setConversationId(null);
    setMessages([]);
    setSource(null);
    setPageText(null);
    setView("workspace");
    setQuestion("");
    questionRef.current?.focus();
  }
  async function removeDoc(doc: Doc) {
    if (
      !window.confirm(
        "Remove " + doc.name + " and all conversations that used it?",
      )
    )
      return;
    setError(null);
    try {
      const result = await api<{ removed_conversations: string[] }>(
        "/documents/" + doc.id,
        { method: "DELETE" },
      );
      if (
        conversationId &&
        result.removed_conversations.includes(conversationId)
      )
        fresh();
      if (source?.document_id === doc.id) setSource(null);
      await refresh();
      setNotice(
        "Document, index entries and conversations that used it were removed.",
      );
    } catch (e) {
      setError((e as Error).message);
    }
  }
  async function removeChat(id: string) {
    try {
      await api("/conversations/" + id, { method: "DELETE" });
      if (id === conversationId) fresh();
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  }
  function inspect(value: Source) {
    setSource(value);
    setPageText(null);
    setSourceError(null);
    sourceRequest.current++;
  }
  async function fullPage() {
    if (!source) return;
    const request = ++sourceRequest.current;
    try {
      const value = await api<{ text: string }>(
        "/documents/" + source.document_id + "/pages/" + source.page,
      );
      if (request === sourceRequest.current) setPageText(value.text);
    } catch (e) {
      if (request === sourceRequest.current)
        setSourceError((e as Error).message);
    }
  }
  async function cancel() {
    if (!pending) return;
    try {
      const value = await post<Message>("/messages/" + pending.id + "/cancel");
      setMessages((previous) =>
        previous.map((m) => (m.id === value.id ? value : m)),
      );
    } catch (e) {
      setError((e as Error).message);
    }
  }
  function toggle(id: string) {
    setSelected((previous) =>
      previous.includes(id)
        ? previous.filter((v) => v !== id)
        : [...previous, id],
    );
  }
  const latest = [...messages].reverse().find((m) => m.sources.length > 0);
  return (
    <div className="app-shell">
      <a className="skip-link" href="#workspace">
        Skip to workspace
      </a>
      <aside className="sidebar">
        <a className="brand" href="/" aria-label="CiteDesk home">
          <span className="brand-icon">
            <Icon name="book" size={24} />
          </span>
          CiteDesk<span className="brand-label">LOCAL</span>
        </a>
        <button className="new-chat" onClick={fresh}>
          <Icon name="plus" />
          New conversation<kbd>↵</kbd>
        </button>
        <p className="nav-label">YOUR WORKSPACE</p>
        <nav aria-label="Workspace navigation">
          {(
            [
              ["workspace", "chat", "Ask your knowledge"],
              ["library", "book", "Document library"],
              ["history", "clock", "Conversations"],
            ] as const
          ).map(([key, icon, label]) => (
            <button
              aria-label={label}
              className={"nav-item " + (view === key ? "selected" : "")}
              key={key}
              onClick={() => setView(key)}
            >
              <Icon name={icon} />
              {label}
              {key === "library" && (
                <span className="nav-counter">{docs.length}</span>
              )}
            </button>
          ))}
        </nav>
        <div className="sources-heading">
          <span>SELECTED SOURCES</span>
          <span>
            {selected.length}/{readyDocs.length}
          </span>
        </div>
        <div className="sidebar-documents">
          {!docs.length ? (
            <div className="sidebar-empty">
              <Icon name="file" size={26} />
              <p>
                Your library is ready
                <br />
                for its first document.
              </p>
            </div>
          ) : (
            docs.map((doc) => (
              <label
                className={
                  "source-option " +
                  (selected.includes(doc.id) ? "checked" : "")
                }
                key={doc.id}
              >
                <input
                  aria-label={"Use " + doc.name}
                  type="checkbox"
                  disabled={doc.status !== "ready"}
                  checked={selected.includes(doc.id)}
                  onChange={() => toggle(doc.id)}
                />
                <Icon name="file" size={17} />
                <span>
                  <strong>{doc.name}</strong>
                  <small>
                    {doc.status === "ready"
                      ? doc.pages +
                        " " +
                        (doc.extension === "pdf" ? "pages" : "text section") +
                        " · " +
                        doc.chunks +
                        " passages"
                      : doc.status === "error"
                        ? "Needs attention"
                        : doc.status === "queued"
                          ? "Queued for indexing"
                          : "Indexing locally…"}
                  </small>
                </span>
                {doc.status === "ready" && <span className="source-dot" />}
              </label>
            ))
          )}
        </div>
        <button
          className="sidebar-upload"
          onClick={() => uploadRef.current?.click()}
          disabled={busy || !ready}
        >
          <Icon name="upload" size={15} />
          Add documents
        </button>
        <div className="sidebar-footer">
          <span className={"status-dot " + (ready ? "green" : "")} />
          <span>
            {ready
              ? "Local workspace ready"
              : health?.models.state === "unavailable"
                ? "Models unavailable"
                : "Loading local models…"}
          </span>
          <p>
            Your documents stay on this server.
            <br />
            No cloud model calls.
          </p>
          <a
            href="https://github.com/SemmAlexx/citedesk"
            target="_blank"
            rel="noreferrer"
          >
            Source & setup <Icon name="arrow" size={13} />
          </a>
        </div>
      </aside>
      <main id="workspace" className="main">
        <header className="topbar">
          <div className="breadcrumbs">
            Workspace<span>/</span>
            <strong>
              {view === "workspace"
                ? "Ask your knowledge"
                : view === "library"
                  ? "Document library"
                  : "Conversations"}
            </strong>
          </div>
          <span className="local-pill">
            <Icon name="shield" size={13} />
            Local inference
          </span>
        </header>
        <div className="page-heading">
          <div>
            <p className="eyebrow">A LITTLE CLARITY, WITH EVERY ANSWER</p>
            <h1>
              {view === "workspace"
                ? "Ask your knowledge."
                : view === "library"
                  ? "A home for your documents."
                  : "Pick up where you left off."}
            </h1>
            <p>
              {view === "workspace"
                ? "Answers from your documents. Sources you can actually open."
                : view === "library"
                  ? "PDFs, Markdown and text. Indexed locally, ready when you are."
                  : "Saved on this server, with the original questions and retrieved evidence."}
            </p>
          </div>
          <button
            className="button secondary"
            onClick={() => uploadRef.current?.click()}
            disabled={busy || !ready}
          >
            <Icon name="upload" size={15} />
            Upload document
          </button>
        </div>
        <input
          ref={uploadRef}
          className="visually-hidden"
          aria-label="Upload a document"
          type="file"
          accept=".pdf,.md,.txt"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) void upload(file);
          }}
        />
        {error && (
          <div className="alert error" role="alert">
            <Icon name="info" />
            {error}
            <button aria-label="Dismiss error" onClick={() => setError(null)}>
              <Icon name="close" size={14} />
            </button>
          </div>
        )}
        {notice && (
          <div className="alert notice" role="status">
            <Icon name="check" />
            {notice}
            <button aria-label="Dismiss notice" onClick={() => setNotice(null)}>
              <Icon name="close" size={14} />
            </button>
          </div>
        )}
        {health?.models.state === "unavailable" && (
          <div className="alert error" role="alert">
            {health.models.error} See the repository setup instructions.
          </div>
        )}
        {view === "workspace" && (
          <div className="workspace-grid">
            <section className="chat-panel" aria-label="Conversation workspace">
              <div className="chat-toolbar">
                <span>
                  <Icon name="chat" size={16} />
                  {conversationId ? "Conversation" : "New conversation"}
                </span>
                <span className="mode-tag">
                  {mode === "local"
                    ? "Qwen3 · on device"
                    : "Source quotes · no generation"}
                </span>
              </div>
              <div className="chat-body">
                {!messages.length ? (
                  <div className="welcome">
                    <div className="welcome-symbol">
                      <Icon name="book" size={34} />
                      <span className="small-sparkle">
                        <Icon name="sparkle" size={15} />
                      </span>
                    </div>
                    <p className="eyebrow">
                      LESS SEARCHING. MORE UNDERSTANDING.
                    </p>
                    <h2>
                      Your documents.
                      <br />A little more useful.
                    </h2>
                    <p>
                      Bring your handbooks, guides and policies.
                      <br />
                      Ask a question. Follow the evidence.
                    </p>
                    {!docs.length ? (
                      <button
                        className="button primary demo-button"
                        disabled={busy || !ready}
                        onClick={seed}
                      >
                        <Icon name="sparkle" size={16} />
                        {busy
                          ? "Adding documents…"
                          : "Try the sample workspace"}
                        <Icon name="arrow" size={15} />
                      </button>
                    ) : (
                      <div className="ready-hint">
                        <span className="status-dot green" />
                        {readyDocs.length} indexed documents · {selected.length}{" "}
                        selected
                      </div>
                    )}
                    <div className="starter-prompts">
                      <span>START WITH A QUESTION</span>
                      {prompts.map((text) => (
                        <button
                          key={text}
                          disabled={!selected.length || busy || !ready}
                          onClick={() => void ask(text)}
                        >
                          {text}
                          <Icon name="arrow" size={14} />
                        </button>
                      ))}
                    </div>
                    {!docs.length && (
                      <p className="synthetic-note">
                        Three original synthetic documents. No real company
                        data.
                      </p>
                    )}
                  </div>
                ) : (
                  <div className="messages">
                    {messages.map((message) => (
                      <article key={message.id} className="exchange">
                        <div className="question-row">
                          <span className="avatar human">YOU</span>
                          <div>{message.question}</div>
                        </div>
                        <div className="answer-row">
                          <span className="avatar assistant">
                            <Icon name="book" size={17} />
                          </span>
                          <div className="answer-content">
                            <div className="answer-label">
                              CiteDesk{" "}
                              <span>
                                {message.mode === "local"
                                  ? "LOCAL MODEL"
                                  : "SOURCE QUOTES"}
                              </span>
                            </div>
                            {active(message) ? (
                              <div className="thinking" role="status">
                                <span className="pulse" />
                                {message.status === "queued"
                                  ? "Queued for the local worker…"
                                  : "Retrieving evidence" +
                                    (message.mode === "local"
                                      ? " and drafting locally…"
                                      : "…")}
                              </div>
                            ) : message.error ? (
                              <div className="answer-error" role="status">
                                {message.error}
                              </div>
                            ) : (
                              <Answer message={message} onSource={inspect} />
                            )}{" "}
                            {message.status === "insufficient" && (
                              <span className="insufficient-tag">
                                Not enough evidence
                              </span>
                            )}
                            {message.sources.length > 0 && (
                              <div className="answer-sources">
                                {message.sources.slice(0, 3).map((value) => (
                                  <button
                                    key={value.citation}
                                    onClick={() => inspect(value)}
                                    aria-label={
                                      "Inspect source " +
                                      value.citation +
                                      " for " +
                                      message.question
                                    }
                                  >
                                    <span>{value.citation}</span>
                                    <Icon name="file" size={12} />
                                    {value.name.replace(/\.(pdf|md|txt)$/, "")}
                                    <small>p. {value.page}</small>
                                  </button>
                                ))}
                              </div>
                            )}
                            {message.metrics.elapsed_ms !== undefined && (
                              <div className="answer-meta">
                                {message.sources.length} passages retrieved ·{" "}
                                {(message.metrics.elapsed_ms / 1000).toFixed(1)}
                                s ·{" "}
                                {message.mode === "local"
                                  ? "Generated on device"
                                  : "Quoted from source text"}
                              </div>
                            )}
                          </div>
                        </div>
                      </article>
                    ))}
                  </div>
                )}
              </div>
              <div className="composer-area">
                <form
                  onSubmit={(event) => {
                    event.preventDefault();
                    void ask();
                  }}
                  className="composer"
                >
                  <label htmlFor="question" className="visually-hidden">
                    Ask a question about your documents
                  </label>
                  <textarea
                    id="question"
                    ref={questionRef}
                    maxLength={800}
                    placeholder={
                      selected.length
                        ? "What would you like to know?"
                        : "Add or select a document to get started…"
                    }
                    value={question}
                    disabled={!ready}
                    onChange={(e) => setQuestion(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        void ask();
                      }
                    }}
                  />
                  <div className="composer-bottom">
                    <label className="mode-picker">
                      <Icon
                        name={mode === "local" ? "sparkle" : "search"}
                        size={14}
                      />
                      <select
                        aria-label="Answer mode"
                        value={mode}
                        onChange={(e) =>
                          setMode(e.target.value as "quotes" | "local")
                        }
                        disabled={Boolean(pending)}
                      >
                        <option value="quotes">Source quotes</option>
                        {health?.models.generator && (
                          <option value="local">Local AI answer</option>
                        )}
                      </select>
                    </label>
                    <div className="send-controls">
                      <span>{selected.length} sources selected</span>
                      {pending ? (
                        <button
                          type="button"
                          className="cancel-button"
                          onClick={cancel}
                        >
                          Stop answer
                        </button>
                      ) : (
                        <button
                          className="send-button"
                          type="submit"
                          aria-label="Send question"
                          disabled={
                            busy ||
                            !question.trim() ||
                            !selected.length ||
                            !ready
                          }
                        >
                          <Icon name="arrow" size={18} />
                        </button>
                      )}
                    </div>
                  </div>
                </form>
                <p className="composer-note">
                  <Icon name="info" size={12} />
                  Check the sources. A citation is a reference, not a guarantee
                  of accuracy.
                </p>
              </div>
            </section>
            <aside className="evidence-panel" aria-label="Source evidence">
              <div className="evidence-heading">
                <span>
                  <Icon name="link" size={16} />
                  Evidence, not guesswork
                </span>
                {source && (
                  <button
                    aria-label="Close source"
                    onClick={() => {
                      setSource(null);
                      sourceRequest.current++;
                    }}
                  >
                    <Icon name="close" size={15} />
                  </button>
                )}
              </div>
              {source ? (
                <div className="source-detail">
                  <div className="source-type">
                    <Icon name="file" size={26} />
                    <span>{source.name.split(".").pop()?.toUpperCase()}</span>
                  </div>
                  <h2>{source.name}</h2>
                  <div className="source-location">
                    Page {source.page}
                    <span>Passage {source.chunk_id}</span>
                  </div>
                  <div className="source-excerpt">
                    <span className="eyebrow">
                      CITED PASSAGE [{source.citation}]
                    </span>
                    <p>{source.text}</p>
                  </div>
                  <button
                    className="button secondary full-page"
                    onClick={fullPage}
                  >
                    <Icon name="book" size={14} />
                    Read full source page
                  </button>
                  {sourceError && <p className="answer-error">{sourceError}</p>}
                  {pageText && (
                    <section className="page-text">
                      <h3>Original extracted text · page {source.page}</h3>
                      <pre>{pageText}</pre>
                    </section>
                  )}
                  <a
                    className="source-download"
                    href={"/api/documents/" + source.document_id + "/download"}
                    download
                  >
                    <Icon name="download" size={14} />
                    Download original document
                  </a>
                  <p className="evidence-note">
                    Source content is shown as text. Retrieved passages are
                    evidence candidates; the model can still make mistakes.
                  </p>
                </div>
              ) : latest ? (
                <div className="evidence-list">
                  <p>
                    Open a citation to see exactly where the evidence came from.
                  </p>
                  {latest.sources.map((value) => (
                    <button key={value.citation} onClick={() => inspect(value)}>
                      <span className="source-number">{value.citation}</span>
                      <div>
                        <strong>{value.name}</strong>
                        <small>Page {value.page} · Retrieved passage</small>
                        <p>{value.text.slice(0, 140)}…</p>
                      </div>
                      <Icon name="arrow" size={13} />
                    </button>
                  ))}
                </div>
              ) : (
                <div className="evidence-empty">
                  <div className="evidence-illustration">
                    <span className="paper paper-back" />
                    <span className="paper paper-front">
                      <i />
                      <i />
                      <i />
                      <b>[1]</b>
                    </span>
                  </div>
                  <h3>Every answer has a trail.</h3>
                  <p>
                    When you ask a question, relevant passages appear here. Open
                    any citation to inspect its source.
                  </p>
                  <div className="evidence-feature">
                    <Icon name="search" />
                    <span>Semantic + keyword retrieval</span>
                  </div>
                  <div className="evidence-feature">
                    <Icon name="file" />
                    <span>Page-level source references</span>
                  </div>
                  <div className="evidence-feature">
                    <Icon name="shield" />
                    <span>Local models. Local documents.</span>
                  </div>
                </div>
              )}
              <div className="evidence-footer">
                CiteDesk 0.1 · English document demo
              </div>
            </aside>
          </div>
        )}
        {view === "library" && (
          <section className="library-panel">
            <div className="section-bar">
              <span>
                {docs.length} documents{" "}
                <small>· {readyDocs.length} indexed</small>
              </span>
              <label className="search-box">
                <Icon name="search" size={15} />
                <input
                  aria-label="Search library"
                  placeholder="Find a document…"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </label>
            </div>
            {!docs.length ? (
              <div className="empty-state">
                <Icon name="book" size={40} />
                <h2>A good answer starts with a source.</h2>
                <p>
                  Upload your own PDF, text or Markdown, or try the original
                  synthetic workspace.
                </p>
                <button
                  className="button primary"
                  disabled={!ready || busy}
                  onClick={seed}
                >
                  Load sample documents
                </button>
              </div>
            ) : (
              <div className="document-cards">
                {docs
                  .filter((doc) =>
                    doc.name.toLowerCase().includes(search.toLowerCase()),
                  )
                  .map((doc) => (
                    <article key={doc.id} className="document-card">
                      <div className="file-square">
                        <Icon name="file" size={26} />
                        <span>{doc.extension.toUpperCase()}</span>
                      </div>
                      <span className={"document-status " + doc.status}>
                        {doc.status === "ready" ? (
                          <>
                            <Icon name="check" size={11} />
                            Indexed
                          </>
                        ) : doc.status === "error" ? (
                          "Needs attention"
                        ) : (
                          "Indexing…"
                        )}
                      </span>
                      <h2>{doc.name}</h2>
                      <p>
                        {doc.status === "ready"
                          ? doc.pages +
                            " " +
                            (doc.extension === "pdf"
                              ? "pages"
                              : "text section") +
                            " · " +
                            doc.chunks +
                            " searchable passages"
                          : doc.error || "Waiting for the local model worker."}
                      </p>
                      <div className="document-card-bottom">
                        <small>
                          {(doc.bytes / 1024).toFixed(1)} KB ·{" "}
                          {date(doc.created_at)}
                        </small>
                        <button
                          onClick={() => void removeDoc(doc)}
                          aria-label={"Remove " + doc.name}
                        >
                          <Icon name="trash" size={15} />
                        </button>
                      </div>
                    </article>
                  ))}
              </div>
            )}
            <div className="library-limits">
              <Icon name="info" size={15} />
              <p>
                PDF, UTF-8 text and Markdown · 4 MiB per file · 80 PDF pages ·
                25 documents.
                <br />
                Scanned PDFs need OCR first. Removing a document also removes
                conversations that used it.
              </p>
            </div>
          </section>
        )}
        {view === "history" && (
          <section className="history-panel">
            <div className="section-bar">
              <span>{conversations.length} recent conversations</span>
              <button className="button secondary" onClick={fresh}>
                <Icon name="plus" size={14} />
                New conversation
              </button>
            </div>
            {!conversations.length ? (
              <div className="empty-state">
                <Icon name="chat" size={40} />
                <h2>Your questions will find a home here.</h2>
                <p>
                  Start a conversation to keep answers and their sources
                  together.
                </p>
              </div>
            ) : (
              conversations.map((chat) => (
                <article key={chat.id} className="history-row">
                  <span className="history-icon">
                    <Icon name="chat" />
                  </span>
                  <button
                    className="history-open"
                    onClick={() => void openChat(chat.id)}
                  >
                    <strong>{chat.title}</strong>
                    <small>
                      {date(chat.updated_at)} · {chat.turns}{" "}
                      {chat.turns === 1 ? "question" : "questions"}
                    </small>
                  </button>
                  <a
                    className="icon-button"
                    href={"/api/conversations/" + chat.id + "/export"}
                    aria-label={"Export " + chat.title}
                    download
                  >
                    <Icon name="download" size={16} />
                  </a>
                  <button
                    className="icon-button"
                    onClick={() => void removeChat(chat.id)}
                    aria-label={"Delete conversation " + chat.title}
                  >
                    <Icon name="trash" size={16} />
                  </button>
                </article>
              ))
            )}
          </section>
        )}
        <footer className="page-footer">
          <span>
            <Icon name="shield" size={12} />
            One local workspace. Your sources in view.
          </span>
          <span>Built to be inspected.</span>
        </footer>
      </main>
    </div>
  );
}
