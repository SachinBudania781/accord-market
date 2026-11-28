"use strict";

const data = window.ACCORD_DATA;
const $ = (id) => document.getElementById(id);
const rupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", minimumFractionDigits: 0, maximumFractionDigits: 2 });
const cash = (value) => value == null ? "—" : rupees.format(value);
const selectedCase = () => data.cases[Number($("case").value)];
let timer = null;
let useTwin = false;

const labels = {
  verified: "Policy verified", missing_priced_bid: "No current priced bid", malformed_line: "Malformed line",
  unknown_sku: "Unknown SKU", duplicate_sku: "Duplicate SKU blocked", stock_limit: "Stock limit blocked",
  outside_request: "Outside original request", price_limit: "Price limit blocked",
};

function draw(record, active) {
  const canvas = $("chart");
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  if (!width || !height) return;
  const scale = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext("2d");
  ctx.scale(scale, scale);
  const left = width < 400 ? 59 : 73;
  const right = width - 15;
  const bottom = height - 28;
  const lowest = Math.min(record.floor, ...record.steps.map((step) => step.bidTotal ?? record.floor));
  const low = Math.max(0, lowest - (record.list - lowest) * .1 - 10);
  const high = record.list + Math.max(10, (record.list - low) * .045);
  const x = (turn) => left + (turn - 1) / Math.max(1, record.steps.length - 1) * (right - left);
  const y = (price) => bottom - (price - low) / (high - low) * (bottom - 17);
  const horizontal = (price, color, dash, lineWidth = 1) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = lineWidth;
    ctx.setLineDash(dash);
    ctx.beginPath();
    ctx.moveTo(left, y(price));
    ctx.lineTo(right, y(price));
    ctx.stroke();
    ctx.setLineDash([]);
  };
  ctx.font = "11px Consolas, monospace";
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  for (let i = 0; i <= 4; i++) {
    const price = low + (high - low) * i / 4;
    horizontal(price, "#e7eaff", []);
    ctx.fillStyle = "#526184";
    ctx.fillText(cash(price), left - 8, y(price));
  }
  horizontal(record.floor, "#7885ac", [4, 4], 1.5);
  ctx.fillStyle = "#e7ebff";
  ctx.fillRect(x(active) - 2, 12, 4, bottom - 10);
  ctx.textAlign = "center";
  for (const step of record.steps) {
    ctx.fillStyle = step.turn === active ? "#2949d3" : "#526184";
    ctx.fillText(String(step.turn), x(step.turn), height - 11);
  }
  for (const [key, color] of [["bidTotal", "#a844b3"], ["offerTotal", "#2b4de3"]]) {
    const points = record.steps.filter((step) => step[key] != null);
    ctx.strokeStyle = color;
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    points.forEach((step, index) => {
      if (index) ctx.lineTo(x(step.turn), y(step[key]));
      else ctx.moveTo(x(step.turn), y(step[key]));
    });
    ctx.stroke();
    for (const step of points) {
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(x(step.turn), y(step[key]), step.turn === active ? 5.3 : 3.0, 0, 2 * Math.PI);
      ctx.fill();
    }
  }
}

function renderTurn() {
  const record = selectedCase();
  const turn = Number($("round").value);
  const step = record.steps[turn - 1];
  const incoming = useTwin ? step.twin : step.buyer;
  $("previous").disabled = turn <= 1;
  $("next").disabled = turn >= record.steps.length;
  $("round-label").textContent = `Round ${turn} / ${record.steps.length}`;
  $("buyer").textContent = incoming.text || "No message text.";
  $("action").textContent = {offer: "Counteroffer", accept: "Accept current bid", walk_away: "Walk away"}[step.seller.type];
  $("amount").textContent = step.seller.type === "accept" ? cash(record.dealTotal) : cash(step.offerTotal);
  $("certificate").textContent = labels[step.audit.certificate] || "—";
  $("confidence").textContent = step.audit.model_weight == null ? "—" : `${Math.round(step.audit.model_weight * 100)}%`;
  $("raw").textContent = JSON.stringify({ buyer: incoming, seller: step.seller, decision: step.audit }, null, 2);
  $("outcome").dataset.closed = record.dealTotal == null ? "walk" : "deal";
  $("outcome").textContent = record.dealTotal == null ? "Walked away" : `Deal at ${cash(record.dealTotal)}`;
  draw(record, turn);
}

function pause() {
  window.clearInterval(timer);
  timer = null;
  $("play").textContent = "Play";
}

function moveTo(turn) {
  $("round").value = String(turn);
  renderTurn();
}

function metric(title, row) {
  const card = document.createElement("article");
  card.className = "metric-card";
  const heading = document.createElement("h3");
  heading.textContent = title;
  const result = document.createElement("p");
  result.className = "metric-number";
  result.textContent = `${row.score.toFixed(2)} / ${row.bound.toFixed(2)}`;
  const detail = document.createElement("p");
  detail.textContent = `${row.capture.toFixed(2)}% of ceiling · ${row.n.toLocaleString()} negotiations · ${row.gap.toFixed(2)} points left`;
  card.append(heading, result, detail);
  return card;
}

for (const [index, record] of data.cases.entries()) {
  const option = document.createElement("option");
  option.value = index;
  option.textContent = record.name;
  $("case").append(option);
}
$("case").addEventListener("change", () => {
  pause();
  $("round").max = selectedCase().steps.length;
  moveTo(1);
});
$("round").addEventListener("input", () => { pause(); renderTurn(); });
$("previous").addEventListener("click", () => { pause(); moveTo(Number($("round").value) - 1); });
$("next").addEventListener("click", () => { pause(); moveTo(Number($("round").value) + 1); });
$("twin").addEventListener("click", () => {
  useTwin = !useTwin;
  $("twin").setAttribute("aria-checked", String(useTwin));
  renderTurn();
});
$("play").addEventListener("click", () => {
  if (timer !== null) { pause(); return; }
  if ($("round").value === $("round").max) moveTo(1);
  $("play").textContent = "Pause";
  timer = window.setInterval(() => {
    moveTo(Number($("round").value) + 1);
    if ($("round").value === $("round").max) pause();
  }, 1050);
});

const headline = data.public[0];
$("hero-score").textContent = headline.accord.score.toFixed(2);
$("hero-comparison").textContent = `vs ${headline.baseline.score.toFixed(1)} baseline · ${(headline.accord.score - headline.baseline.score).toFixed(1)} points gained`;
$("hero-foot").textContent = `Calculated upper bound ${data.defaultBound.upper_bound.toFixed(2)} points · ${data.defaultBound.zero_profit_cases} of ${headline.accord.n} cases have no profitable legal deal.`;
const suiteNames = {public: "Official public buyers", stress: "Independent stress buyers", transfer: "Additional buying styles", unseen: "Randomized buying windows"};
for (const group of data.groups.filter(row => row.split === "new seeds")) {
  $("metrics").append(metric(suiteNames[group.suite], group));
}
for (const [buyer, row] of Object.entries(data.buyerTypes)) {
  const tr = document.createElement("tr");
  const title = document.createElement("th");
  title.scope = "row";
  title.textContent = buyer.replaceAll("_", " ").replace(/^./, c => c.toUpperCase());
  tr.append(title);
  for (const key of ["v2", "score", "bound", "gap", "capture"]) {
    const cell = document.createElement("td");
    cell.textContent = row[key].toFixed(2) + (key === "capture" ? "%" : "");
    tr.append(cell);
  }
  $("buyer-metrics").append(tr);
}
$("round").max = selectedCase().steps.length;
renderTurn();
new ResizeObserver(() => draw(selectedCase(), Number($("round").value))).observe($("chart"));
