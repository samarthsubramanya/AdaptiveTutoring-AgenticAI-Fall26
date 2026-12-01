import { useEffect, useRef, useState } from "react";
import Icon from "./components/Icon";
import type { IconName } from "./components/Icon";
import type { RequestSummary } from "./lib/types";
import { useSnapshot } from "./hooks/useSnapshot";
import Chat from "./pages/Chat";
import Observability from "./pages/Observability";
import Learning from "./pages/Learning";

type View = "chat" | "observability" | "learning";
const navigation: { id: View; label: string; icon: IconName }[] = [
  { id: "chat", label: "Chat", icon: "Compass" },
  { id: "observability", label: "Observability", icon: "ChartColumn" },
  { id: "learning", label: "Offline Learning", icon: "BookOpen" },
];
function route() {
  const [view, id] = location.hash.replace(/^#\//, "").split("/");
  return {
    view: (navigation.some((n) => n.id === view) ? view : "chat") as View,
    id: id || "",
  };
}
export default function App() {
  const [current, setCurrent] = useState(route);
  const [menu, setMenu] = useState(false);
  const [mobile, setMobile] = useState(
    () => matchMedia("(max-width: 700px)").matches,
  );
  useEffect(() => {
    const q = matchMedia("(max-width: 700px)");
    const change = () => {
      setMobile(q.matches);
      setMenu(false);
    };
    q.addEventListener("change", change);
    return () => q.removeEventListener("change", change);
  }, []);
  const sidebar = useRef<HTMLElement>(null);
  const requests = useSnapshot<RequestSummary[]>("/dashboard/requests", 3500);
  useEffect(() => {
    const change = () => {
      setCurrent(route());
      setMenu(false);
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  useEffect(() => {
    document.getElementById("main-content")?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, [current.view, current.id]);
  useEffect(() => {
    if (!menu) return;
    const before = document.activeElement as HTMLElement;
    const items = sidebar.current?.querySelectorAll<HTMLElement>("a,button");
    items?.[0]?.focus();
    function keys(e: KeyboardEvent) {
      if (e.key === "Escape") setMenu(false);
      if (e.key === "Tab" && items?.length) {
        const first = items[0],
          last = items[items.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    }
    document.addEventListener("keydown", keys);
    return () => {
      document.removeEventListener("keydown", keys);
      before?.focus();
    };
  }, [menu]);
  const title = navigation.find((n) => n.id === current.view)!.label;
  const streamlit =
    import.meta.env.VITE_STREAMLIT_URL || "http://127.0.0.1:8501";
  return (
    <div className="app-shell">
      <a
        className="skip-link"
        href="#main-content"
        onClick={(e) => {
          e.preventDefault();
          document.getElementById("main-content")?.focus();
        }}
      >
        Skip to content
      </a>
      {menu && (
        <button
          className="sidebar-backdrop"
          aria-label="Close navigation"
          onClick={() => setMenu(false)}
        />
      )}
      <aside
        className={`sidebar ${menu ? "mobile-open" : ""}`}
        ref={sidebar}
        inert={mobile && !menu}
        role={mobile && menu ? "dialog" : undefined}
        aria-modal={mobile && menu ? true : undefined}
        aria-label="Main navigation"
      >
        <a className="brand" href="#/chat">
          <span className="brand-mark">
            <i />
            <i />
            <i />
            <i />
          </span>
          <span>
            kernel<span className="brand-dot">.</span>
            <small>AGENT WORKSPACE</small>
          </span>
        </a>
        <div className="sidebar-section-label">YOUR WORKSPACE</div>
        <nav>
          {navigation.map((n) => (
            <a
              key={n.id}
              href={`#/${n.id}`}
              className={current.view === n.id ? "active" : ""}
              aria-current={current.view === n.id ? "page" : undefined}
            >
              <Icon name={n.icon} size={20} />
              <span>{n.label}</span>
            </a>
          ))}
        </nav>
        <a className="workspace-new" href="#/chat">
          <Icon name="Plus" size={17} /> New request
        </a>
        <div className="sidebar-section-label">RECENT REQUESTS</div>
        <div className="recent-requests">
          {requests.data?.map((r) => (
            <a
              href={`#/chat/${encodeURIComponent(r.request_id)}`}
              key={r.request_id}
              className={current.id === r.request_id ? "selected" : ""}
              title={r.query}
            >
              <span>{r.query}</span>
              <small>
                {r.status} · {r.completed_tasks}/{r.task_count} tasks
              </small>
            </a>
          ))}
          {!requests.data?.length && (
            <p className="sidebar-empty">
              {requests.loading
                ? "Loading…"
                : requests.error
                  ? "Request list unavailable"
                  : "Your requests will appear here."}
            </p>
          )}
        </div>
        <div className="sidebar-bottom">
          <a href={streamlit} target="_blank" rel="noreferrer">
            <Icon name="ExternalLink" size={17} />
            <span>Compare with Streamlit</span>
            <Icon name="ArrowUpRight" size={15} />
          </a>
          <small className="sidebar-footnote">
            One runtime. Two interfaces.
          </small>
        </div>
      </aside>
      <div className="main-shell" inert={mobile && menu}>
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="mobile-menu"
              aria-label="Open navigation"
              onClick={() => setMenu(!menu)}
            >
              <Icon name="Menu" />
            </button>
            <span>Workspace</span>
            <Icon name="ChevronRight" size={14} />
            <strong>{title}</strong>
          </div>
          <span
            className={`connection ${requests.error ? "offline" : "online"}`}
          >
            <span />
            {requests.error
              ? "API unavailable"
              : requests.data
                ? "Connected to KernelAI"
                : "Connecting…"}
          </span>
        </header>
        <main id="main-content" className="main-content" tabIndex={-1}>
          {current.view === "chat" && (
            <Chat
              requestId={current.id}
              onSubmitted={(id) => {
                requests.refresh();
                location.hash = `/chat/${encodeURIComponent(id)}`;
              }}
            />
          )}
          {current.view === "observability" && (
            <Observability key={current.id} initialId={current.id} />
          )}
          {current.view === "learning" && <Learning />}
        </main>
        <footer className="app-footer">
          <span>KERNELAI · AGENT WORKSPACE</span>
          <span>Chat. Observe. Learn.</span>
        </footer>
      </div>
    </div>
  );
}
