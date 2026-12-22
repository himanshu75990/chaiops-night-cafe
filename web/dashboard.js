// The browser shows the policy. The independent Python CLI enforces it in CI.
const byId = id => document.getElementById(id);
const button = byId("refresh");
const ticks = byId("ticks");
for (let i = 0; i < 24; i++) {
  ticks.append(document.createElement("span"));
}

// Only the static preview defines samples. The local app always calls the API.
let scenario = "normal";

async function probe(path) {
  if (window.chaiSamples) return window.chaiSamples[scenario][path];
  try {
    const response = await fetch(path, { signal: AbortSignal.timeout(2000) });
    const data = await response.json();
    return { status: response.status, data, id: response.headers.get("X-Request-ID") };
  } catch {
    return { status: 0, data: null, id: null };
  }
}

function showRow(id, status, ok) {
  const row = byId(id);
  row.className = ok ? "check pass" : "check hold";
  row.querySelector("i").textContent = ok ? "✓" : "!";
  row.querySelector("b").textContent = status ? `${status} · ${ok ? "Pass" : "Fail"}` : "No data";
}

async function refresh() {
  if (button.disabled) return;
  button.disabled = true;
  const [live, ready, quote] = await Promise.all([
    probe("/live"), probe("/ready"), probe("/quote?cups=2")
  ]);
  const total = quote.data?.total_inr;
  const liveOK = live.status === 200 && live.data?.status === "live";
  const readyOK = ready.status === 200 && ready.data?.status === "ready";
  const billOK = quote.status === 200 && quote.data?.cups === 2 && total === 50;
  const passes = [liveOK, readyOK, billOK].filter(Boolean).length;
  const passed = passes === 3;
  const state = passed ? "pass" : "hold";
  showRow("live", live.status, liveOK);
  showRow("ready", ready.status, readyOK);
  showRow("quote", quote.status, billOK);

  let reason = "Two cups of chai cost ₹50, just as the menu says.";
  if (!live.status || !ready.status || !quote.status) {
    reason = "Missing response. Check the server, port and network first.";
  } else if (!liveOK) {
    reason = "Liveness failed. Check the process and its logs.";
  } else if (!readyOK) {
    reason = "The process is alive but the price config is invalid.";
  } else if (!billOK) {
    reason = quote.data?.cups === 2 && Number.isInteger(total)
      ? `The café quoted ₹${total} for two cups. The menu says ₹50.`
      : "The café did not return the expected bill.";
  }
  byId("result").className = `hero ${state}`;
  byId("verdict").textContent = state.toUpperCase();
  byId("title").textContent = passed ? "Ready to ship" : "Pause the release";
  byId("reason").textContent = reason;
  byId("actual").textContent = Number.isInteger(total) ? `₹${total}` : "—";
  byId("stamp").textContent = billOK ? "Matched" : "Mismatch";
  if (quote.status !== 200) byId("stamp").textContent = "No bill";
  byId("score").textContent = `${passes} of 3 passed`;
  byId("payload").textContent = quote.data ? JSON.stringify(quote.data, null, 2) : "No response";
  byId("request").textContent = quote.id || "—";
  byId("time").textContent = "Last check · " + new Date().toLocaleTimeString();
  ticks.firstElementChild.remove();
  const tick = document.createElement("span");
  tick.className = state;
  tick.title = `${state.toUpperCase()} · ${new Date().toLocaleTimeString()}`;
  ticks.append(tick);
  button.disabled = false;
}

button.addEventListener("click", refresh);
if (window.chaiSamples) {
  function replayScenario() {
    const name = location.hash.slice(1);
    scenario = ["bad", "drift"].includes(name) ? name : "normal";
    for (const link of document.querySelectorAll(".examples a")) {
      link.setAttribute("aria-current", link.hash === "#" + scenario ? "true" : "false");
    }
    refresh();
  }
  window.addEventListener("hashchange", replayScenario);
  replayScenario();
} else {
  refresh();
  setInterval(refresh, 5000);
}
