import { useEffect, useState } from "react";

// Mirrors the JSON returned by the API's GET /health
type Health = {
  status: "ok" | "degraded";
  checks: { db: string; redis: string };
};

// Set in frontend/.env. Vite only exposes variables that start with VITE_.
const API_URL = import.meta.env.VITE_API_URL as string;

export default function App() {
  // null means "no data yet". Changing state makes React draw the component again.
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Runs once, after the first draw (the [] at the end means "no dependencies").
  useEffect(() => {
    async function load() {
      try {
        const res = await fetch(`${API_URL}/health`);
        // A degraded API answers 503 *with* a JSON body. fetch only throws when the
        // network fails (server down, CORS blocked), so read the body either way.
        const data: Health = await res.json();
        setHealth(data);
      } catch (e) {
        setError(String(e));
      }
    }
    load();
  }, []);

  return (
    <main style={{ fontFamily: "sans-serif", padding: 24 }}>
      <h1>RM Copilot</h1>

      {error && <p style={{ color: "crimson" }}>Cannot reach API: {error}</p>}
      {!error && !health && <p>Checking API…</p>}

      {health && (
        <>
          <p>
            API status: <strong>{health.status}</strong>
          </p>
          <ul>
            <li>Database: {health.checks.db}</li>
            <li>Redis: {health.checks.redis}</li>
          </ul>
        </>
      )}
    </main>
  );
}
