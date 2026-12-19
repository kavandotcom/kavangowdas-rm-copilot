# 03. React, Vite, TypeScript and CORS

**Goal of this file:** by the end you can build `frontend/`, a page that calls your API's `/health` endpoint and shows the result, and you understand why it fails with a CORS error until you fix the server.

**Assumes:** you can read basic code, but little or no JavaScript. Part 1 covers the language you need.

**Contents**
1. JavaScript and TypeScript you need
2. What React is, with a counter example
3. Fetching data in React
4. Vite: scaffolding and running
5. Building the `/health` page, step by step
6. CORS: why the browser blocks you, and the fix
7. Exercises
8. Check yourself

---

## 1. JavaScript and TypeScript you need

### Variables and functions
```js
const name = "Asha";          // const: can't be reassigned (use this by default)
let count = 0;                // let: can be reassigned
count = count + 1;

function add(a, b) { return a + b; }
const add2 = (a, b) => a + b;     // arrow function, same thing, shorter
```

### Objects and arrays
```js
const employee = { name: "Asha", location: "Bangalore" };
employee.name;                          // "Asha"
const { name, location } = employee;    // destructuring: pull fields out

const skills = ["Java", "AWS"];
skills.map((s) => s.toUpperCase());     // ["JAVA", "AWS"]
```
`map` makes a new array by transforming each item. React uses it constantly to turn data lists into UI lists.

### Promises and async/await
Network calls take time. JavaScript doesn't freeze while waiting; the call returns a **Promise** (a value that will arrive later).

```js
const response = await fetch("http://localhost:8000/health");  // wait for the reply
const data = await response.json();                             // wait for the body
```
`await` can only be used inside an `async` function. This is the same idea as `async/await` in your FastAPI code.

### TypeScript = JavaScript with types
TypeScript adds type annotations that are checked **before** the code runs, and then erased.

```ts
let count: number = 0;
count = "hello";            // error caught in your editor

type Health = {
  status: "ok" | "degraded";                // union: only these two strings allowed
  checks: { db: string; redis: string };
};

function show(h: Health) { return h.status; }
```
The `Health` type matches your FastAPI response from [backend/app/api/health.py](../../backend/app/api/health.py):
```json
{"status": "ok", "checks": {"db": "ok", "redis": "ok"}}
```
Types make your editor catch typos like `h.statu` immediately.

### Node and npm
**Node** runs JavaScript outside a browser (needed for build tools). **npm** installs packages, the way `uv add` does for Python. Check you have Node 20 or newer:
```bash
node --version      # v20.x or higher
npm --version
```
Install via `brew install node` if missing.

---

## 2. What React is, with a counter example

React builds user interfaces from **components**: functions that return a description of what to show (written in **JSX**, HTML-looking syntax inside JavaScript).

```tsx
function Greeting() {
  return <h1>Hello, Asha</h1>;
}
```

### Props: inputs to a component
```tsx
function Greeting({ name }: { name: string }) {
  return <h1>Hello, {name}</h1>;         // {} inserts a JavaScript value
}

// using it:
<Greeting name="Asha" />
<Greeting name="Ravi" />
```

### State: data that changes
The key idea of React: **the screen is a function of state.** You never edit the page directly. You change state, and React re-draws.

```tsx
import { useState } from "react";

function Counter() {
  const [count, setCount] = useState(0);      // initial value 0

  return (
    <button onClick={() => setCount(count + 1)}>
      Clicked {count} times
    </button>
  );
}
```

Step by step:
1. `useState(0)` returns a pair: the current value (`count`) and a function to change it (`setCount`).
2. First render shows "Clicked 0 times".
3. A click calls `setCount(1)`.
4. React sees state changed, **re-runs `Counter`**, which now returns "Clicked 1 times", and updates the page.

Two rules: never assign `count = 5` directly (React won't notice), and always use the setter.

### Rendering lists
```tsx
const skills = ["Java", "AWS", "SQL"];

<ul>
  {skills.map((s) => <li key={s}>{s}</li>)}
</ul>
```
`key` must be unique per item so React can track which is which.

---

## 3. Fetching data in React

Fetching is a **side effect** (something outside "compute the UI"). React gives you `useEffect` for it.

```tsx
useEffect(() => {
  // code to run after the component appears on screen
}, []);       // [] = dependencies. Empty means "run once, when first shown"
```

Problem: a fetch takes time and can fail. The component must handle three situations:

| State | What to show |
| --- | --- |
| loading | "Loading…" |
| success | the data |
| error | a message |

So you keep three pieces of state:

```tsx
const [health, setHealth] = useState<Health | null>(null);   // null = no data yet
const [error, setError] = useState<string | null>(null);
```

Then the render logic checks them in order:
```tsx
if (error) return <p>Cannot reach API: {error}</p>;
if (!health) return <p>Loading…</p>;
return <pre>{JSON.stringify(health, null, 2)}</pre>;
```

### A note on error responses
`fetch` only *throws* when the network fails (server down, CORS blocked). A response with status 503 is **not** an exception, because the server did answer. Your `/health` returns a JSON body even when degraded, so:

```tsx
const res = await fetch(url);
const data = await res.json();       // 503 still has a JSON body
// res.ok is false for 503, data.status is "degraded"
```
That's why the example below reads the body regardless of `res.ok`.

---

## 4. Vite: scaffolding and running

Vite is the tool that serves your frontend during development (with instant hot reload) and builds it for production.

From the **repo root**:
```bash
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
npm run dev
```
Expected:
```
  VITE v5.x  ready in 300 ms
  ➜  Local:   http://localhost:5173/
```
Open that URL: you'll see the starter page with a counter. Edit `src/App.tsx`, save, and the browser updates without refresh.

### What the files are
```
frontend/
├── index.html          # the single HTML page; has <div id="root">
├── package.json        # dependencies and scripts (like pyproject.toml)
├── vite.config.ts      # Vite settings
├── tsconfig*.json      # TypeScript settings
└── src/
    ├── main.tsx        # entry point: mounts <App /> into #root
    ├── App.tsx         # your top-level component (we edit this)
    └── App.css, index.css
```
`npm run dev` = start dev server. `npm run build` = produce optimised files in `dist/`.

### Environment variables
Vite exposes only variables starting with `VITE_` to your code. Create `frontend/.env`:
```
VITE_API_URL=http://localhost:8000
```
Read it in code as `import.meta.env.VITE_API_URL`. Why not hard-code the URL? In Stage 8 the API lives at a different address.

Make sure `frontend/.env` and `frontend/node_modules` are in `.gitignore` (`node_modules` usually already is in the Vite template).

---

## 5. Building the `/health` page, step by step

Replace the contents of `frontend/src/App.tsx`:

```tsx
import { useEffect, useState } from "react";

type Health = {
  status: "ok" | "degraded";
  checks: { db: string; redis: string };
};

const API_URL = import.meta.env.VITE_API_URL as string;

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const res = await fetch(`${API_URL}/health`);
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
```

Walking through it:
1. First render: `health` and `error` are both `null`, so "Checking API…" shows.
2. After the first render, `useEffect` runs `load()`.
3. `fetch` calls your FastAPI app. On success `setHealth(data)` triggers a re-render, which shows the status and checks.
4. On a network failure `setError(...)` shows the red message.

Why define `async function load()` inside the effect? `useEffect`'s callback can't itself be `async`. Define an async function inside and call it.

**Dev-mode quirk:** with `React.StrictMode` (in the template's `main.tsx`), React runs effects twice in development to help catch bugs. You'll see two `/health` requests in the API logs. That's expected and doesn't happen in production.

### Run it
Terminal 1 (API): `cd backend && uv run uvicorn app.main:app --reload --port 8000`
Terminal 2 (UI): `cd frontend && npm run dev`
Open `http://localhost:5173`.

**You will see the red error message.** That's CORS, and fixing it is the next part.

---

## 6. CORS: why the browser blocks you, and the fix

### The error
Open the browser's developer tools (Cmd+Option+J in Chrome) → Console:

```
Access to fetch at 'http://localhost:8000/health' from origin 'http://localhost:5173'
has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present
on the requested resource.
```

Yet `curl localhost:8000/health` worked. Why?

### The rule: same-origin policy
An **origin** is scheme + host + **port**:

| URL | Origin |
| --- | --- |
| `http://localhost:5173/page` | `http://localhost:5173` |
| `http://localhost:8000/health` | `http://localhost:8000` |

Different ports mean different origins. Browsers have a security rule: JavaScript on one origin may **not read** responses from another origin, unless that other server explicitly allows it.

Why the rule exists: imagine you're logged into your bank in one tab. Without it, any random website in another tab could make requests to your bank *with your cookies* and read your balance. The rule stops that.

Key points:
- The **browser** enforces it. `curl`, Postman and your Python scripts don't, which is why `curl` works.
- The **server** grants permission, by sending a response header: `Access-Control-Allow-Origin: http://localhost:5173`.
- The request often *does reach* your server (check the API logs, you'll see `GET /health 200`). The browser then refuses to give the response to your JavaScript. The block is on reading, not sending.

### See the header with curl
Before the fix:
```bash
curl -i -H "Origin: http://localhost:5173" http://127.0.0.1:8000/health
```
The response headers have no `access-control-allow-origin` line. After the fix they will.

### The fix, in FastAPI
In [backend/app/main.py](../../backend/app/main.py), add after creating `app`:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
```
**Middleware** is code that wraps every request/response. This one adds the CORS headers.

Restart is automatic with `--reload`. Now retry the curl:
```bash
curl -i -H "Origin: http://localhost:5173" http://127.0.0.1:8000/health
```
You should see:
```
access-control-allow-origin: http://localhost:5173
```
And refresh the page. It now shows the status.

Good practice:
- List specific origins. Avoid `["*"]` once you use cookies or auth.
- Don't hard-code it; add an `cors_origins` setting to `Settings` (default `["http://localhost:5173"]`), since production uses a different origin.

### Preflight requests
Simple GET requests are sent straight away. But for "non-simple" requests (a `POST` with `Content-Type: application/json`, or custom headers like `Authorization`) the browser first sends an automatic **preflight**: an `OPTIONS` request asking "would you allow this?" Only if the server answers with the right headers does the browser send the real request.

You'll hit this in Stage 3 when the chat UI POSTs JSON. Try it now:
```bash
curl -i -X OPTIONS http://127.0.0.1:8000/health \
  -H "Origin: http://localhost:5173" \
  -H "Access-Control-Request-Method: POST"
```
With the middleware in place the response includes `access-control-allow-origin` and `access-control-allow-methods`. Without it you'd get `405 Method Not Allowed` and the browser would block the real POST.

Typical mistake: CORS error appears only on POST but GET works. The cause is the preflight not being handled. The middleware handles it for you.

---

## 7. Exercises

1. **Counter.** In a fresh Vite app, build the `Counter`. Add a "Reset" button. Add a second state value `step` with a number input that changes how much each click adds.
2. **Lists.** Hard-code an array of 3 employees (`{name, location}`) and render them as a `<ul>`. Add a text input that filters the list by location (new state `filter`).
3. **Reproduce CORS.** Build the `/health` page *before* adding the middleware. Copy the console error. Check the API log: did the request reach the server? Then add the middleware and confirm the fix.
4. **Degraded state.** Run `docker compose stop db`, refresh the page. It should show `degraded` and `db: error: ...`. Restart with `docker compose start db`.
5. **API down.** Stop uvicorn entirely and refresh. You should see the red "Cannot reach API" message. Why is this different from the CORS error you saw earlier? (Hint: in both cases `fetch` throws, so look at the message text.)
6. **Preflight.** Run the OPTIONS curl command with and without the middleware and compare.

---

## 8. Check yourself

**Q1. Why does `curl` succeed while the browser console shows a CORS error?**
CORS is enforced by browsers, not by servers or `curl`. The server must send `Access-Control-Allow-Origin` for the browser to let the page's JavaScript read the response.

**Q2. Are `http://localhost:5173` and `http://localhost:8000` the same origin?**
No. The port differs, and origin = scheme + host + port.

**Q3. What does `useState` return?**
A pair: the current value and a function that updates it and triggers a re-render.

**Q4. What does `useEffect(() => {...}, [])` do?**
Runs the function once after the component first appears.

**Q5. Why does the page keep working when `/health` returns 503?**
`fetch` doesn't throw on 503; the body is still valid JSON, and the code displays `status: "degraded"`.

**Q6. Why can't the `useEffect` callback be `async`?**
It must return nothing or a cleanup function, not a Promise. Define an inner async function and call it.

**Q7. What's a preflight request, and when is it sent?**
An automatic `OPTIONS` request made before non-simple requests (JSON POST, custom headers) to check whether the server permits them.

**Q8. Why do Vite env variables start with `VITE_`?**
Only prefixed variables are exposed to browser code, preventing accidental leaks of other environment variables.

**Q9. Why is `allow_origins=["*"]` risky?**
Any website could read responses from your API in a user's browser. Fine for a public, unauthenticated API; avoid with cookies or auth.
