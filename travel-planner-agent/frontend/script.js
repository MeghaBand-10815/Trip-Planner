const $ = (id) => document.getElementById(id);
const inr = (n) => "₹" + Math.round(Number(n) || 0).toLocaleString("en-IN");

function el(tag, className, text) {
  const e = document.createElement(tag);
  if (className) e.className = className;
  if (text !== undefined) e.textContent = text;
  return e;
}

function showError(msg) {
  $("error").textContent = msg || "";
  $("error").classList.toggle("hidden", !msg);
}

async function planTrip() {
  showError("");
  const destination = $("destination").value.trim();
  if (destination.length < 2) return showError("Please enter a destination.");

  const body = {
    destination,
    days: parseInt($("days").value, 10) || 3,
    budget_inr: parseInt($("budget").value, 10) || 15000,
    travelers: parseInt($("travelers").value, 10) || 1,
    interests: $("interests").value.split(",").map((s) => s.trim()).filter(Boolean),
  };

  $("loading").classList.remove("hidden");
  $("result").classList.add("hidden");
  $("plan-btn").disabled = true;
  try {
    const res = await fetch("/api/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const detail = Array.isArray(data.detail) ? "Please check your input (days 1-10, budget at least 1000)." : data.detail;
      throw new Error(detail || "Something went wrong");
    }
    render(data.itinerary, data.trace, body.budget_inr);
  } catch (e) {
    showError(e.message);
  } finally {
    $("loading").classList.add("hidden");
    $("plan-btn").disabled = false;
  }
}

function render(plan, trace, budget) {
  $("title").textContent = `Trip to ${plan.destination || "your destination"}`;
  $("summary").textContent = plan.summary || "";

  const total = Number(plan.total_estimated_cost_inr) || 0;
  const within = plan.within_budget !== false && total <= budget;
  const totalEl = $("total");
  totalEl.textContent = `Estimated cost: ${inr(total)} of ${inr(budget)} ${within ? "✅ within budget" : "⚠️ over budget"}`;
  totalEl.className = "total " + (within ? "ok" : "over");

  const bars = $("budget-bars");
  bars.replaceChildren();
  const items = plan.budget_breakdown || [];
  const max = Math.max(1, ...items.map((b) => Number(b.amount_inr) || 0));
  items.forEach((b) => {
    const row = el("div", "bar-row");
    const track = el("div", "bar-track");
    const fill = el("div", "bar-fill");
    fill.style.width = ((Number(b.amount_inr) || 0) / max) * 100 + "%";
    track.appendChild(fill);
    row.append(el("span", "bar-label", b.category), track, el("span", "bar-amt", inr(b.amount_inr)));
    bars.appendChild(row);
  });

  const daysBox = $("days-box");
  daysBox.replaceChildren();
  (plan.days || []).forEach((d) => {
    const card = el("div", "card");
    const head = el("div", "day-head");
    head.append(el("h3", "", `Day ${d.day}: ${d.title || ""}`), el("span", "weather", "🌤️ " + (d.weather || "")));
    card.appendChild(head);
    (d.activities || []).forEach((a) => {
      const row = el("div", "act");
      const left = el("div");
      left.append(el("div", "time", a.time || ""), el("strong", "", a.place || ""), el("div", "muted", a.note || ""));
      row.append(left, el("span", "cost", inr(a.cost_inr)));
      card.appendChild(row);
    });
    daysBox.appendChild(card);
  });

  $("tips").replaceChildren(...(plan.tips || []).map((t) => el("li", "", t)));
  $("tips-card").classList.toggle("hidden", !(plan.tips || []).length);

  $("trace").replaceChildren(
    ...trace.map((t) => {
      const text = t.type === "tool"
        ? `Step ${t.step}: called ${t.tool}(${JSON.stringify(t.args)}) ${t.ok ? "✅" : "❌"}`
        : `Step ${t.step}: ${t.message}`;
      return el("li", t.ok === false ? "fail" : "", text);
    })
  );

  $("result").classList.remove("hidden");
  $("result").scrollIntoView({ behavior: "smooth" });
}

$("plan-btn").addEventListener("click", planTrip);
