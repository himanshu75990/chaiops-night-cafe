// The browser shows the policy. The independent Python CLI enforces it in CI.
const byId = id => document.getElementById(id);
const button = byId("refresh");
const demo = Boolean(window.chaiSamples);
const ticks = byId("ticks");
for (let i = 0; i < 24; i++) {
  ticks.append(document.createElement("span"));
}

// Only the static preview defines samples. The local app always calls the API.
let scenario = "normal";

async function probe(path) {
  if (demo) return window.chaiSamples[scenario][path];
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

function rememberCheck(state) {
  ticks.firstElementChild.remove();
  const tick = document.createElement("span");
  tick.className = state;
  tick.title = `${state.toUpperCase()} · ${new Date().toLocaleTimeString()}`;
  ticks.append(tick);

  const ok = ticks.querySelectorAll(".pass").length;
  const held = ticks.querySelectorAll(".hold").length;
  byId("passCount").textContent = `Pass ${ok}`;
  byId("holdCount").textContent = `Hold ${held}`;
  ticks.setAttribute("aria-label", `Recent checks: ${ok} passed, ${held} held. Newest: ${state}.`);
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
  let advice = "";
  if (!live.status || !ready.status || !quote.status) {
    reason = "One or more checks returned no usable response.";
    advice = "Confirm the server is running on the expected port. Check for a timeout or a non-JSON reply before retrying.";
  } else if (!liveOK) {
    reason = "The service failed its liveness check.";
    advice = "Inspect the server logs and verify the /live response before attempting a restart.";
  } else if (!readyOK) {
    reason = "The server is running, but it cannot read a valid price.";
    advice = demo
      ? 'This example uses "25" as text. The price must be a number. Return to normal to compare the two responses.'
      : "Check the active price file. The price must be a whole number. If this is a drill, run python ops.py reset, then check again.";
  } else if (!billOK) {
    reason = quote.data?.cups === 2 && Number.isInteger(total)
      ? `The café quoted ₹${total} for two cups. The menu says ₹50.`
      : "The café did not return the expected bill.";
    advice = demo
      ? "All three requests returned 200. The rate changed from ₹25 to ₹250 per cup. Compare the receipt with the approved menu before releasing."
      : "Match the request ID to the log, then compare the current price with the approved ₹25 per cup. Recheck the bill after an authorized fix.";
  }
  byId("result").className = `hero ${state}`;
  byId("verdict").textContent = state.toUpperCase();
  byId("title").textContent = passed ? "Ready to ship" : "Pause the release";
  // Don't repeat an identical announcement for every background check.
  if (byId("reason").textContent !== reason) byId("reason").textContent = reason;
  byId("hint").hidden = !advice;
  byId("advice").textContent = advice;
  byId("actual").textContent = Number.isInteger(total) ? `₹${total}` : "—";
  byId("stamp").textContent = billOK ? "Matched" : "Mismatch";
  if (quote.status !== 200) byId("stamp").textContent = "No bill";
  byId("score").textContent = `${passes} of 3 passed`;
  byId("payload").textContent = quote.data ? JSON.stringify(quote.data, null, 2) : "No response";
  byId("request").textContent = quote.id || "—";
  byId("time").textContent = "Last check · " + new Date().toLocaleTimeString();
  rememberCheck(state);
  button.disabled = false;
}

button.addEventListener("click", refresh);
if (demo) {
  function replayScenario() {
    const name = location.hash.slice(1);
    scenario = ["bad", "drift"].includes(name) ? name : "normal";
    const shortcut = byId("nextScenario");
    shortcut.href = scenario === "normal" ? "#drift" : "#normal";
    shortcut.textContent = scenario === "normal" ? "Try price drift →" : "Back to normal →";
    for (const link of document.querySelectorAll(".examples a")) {
      link.setAttribute("aria-current", link.hash === "#" + scenario ? "true" : "false");
    }
    refresh();
  }
  window.addEventListener("hashchange", replayScenario);
  replayScenario();
} else {
  // Pause polling to keep a request ID on screen while looking through logs.
  const pause = byId("autoCheck");
  let timer = setInterval(refresh, 5000);
  pause.addEventListener("click", () => {
    if (timer !== null) {
      clearInterval(timer);
      timer = null;
      pause.textContent = "Resume 5s checks";
    } else {
      timer = setInterval(refresh, 5000);
      pause.textContent = "Pause 5s checks";
      refresh();
    }
  });
  refresh();
}
