import { Routes, Route, Link, useLocation } from "react-router-dom";
import Dashboard from "./pages/Dashboard.jsx";
import RunDetail from "./pages/RunDetail.jsx";
import CompareRuns from "./pages/CompareRuns.jsx";

function NavLink({ to, children }) {
  const location = useLocation();
  const active = location.pathname === to;
  return (
    <Link
      to={to}
      className={`text-sm font-medium px-3 py-1.5 rounded-md transition-colors ${
        active ? "bg-ink-800 text-phosphor" : "text-mist-400 hover:text-mist-100"
      }`}
    >
      {children}
    </Link>
  );
}

export default function App() {
  return (
    <div className="min-h-screen">
      <header className="border-b border-ink-600 bg-ink-950/90 backdrop-blur sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-6 h-14 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-phosphor shadow-[0_0_8px_2px_rgba(53,208,186,0.6)]" />
            <span className="font-display font-semibold tracking-tight text-mist-100">
              AgentEval
            </span>
          </Link>
          <nav className="flex items-center gap-1">
            <NavLink to="/">Dashboard</NavLink>
          </nav>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-8">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/runs/:runId" element={<RunDetail />} />
          <Route path="/compare/:currentRunId/:baselineRunId" element={<CompareRuns />} />
        </Routes>
      </main>
    </div>
  );
}
