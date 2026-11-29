const svgNS = "http://www.w3.org/2000/svg";
export const axes = [
  { key: "wer", label: "WER", unit: "%", digits: 1 },
  { key: "exact", label: "Exact", unit: "%", digits: 1, high: true },
  { key: "rtf", label: "RTF", unit: "×", digits: 3 },
  { key: "ram", label: "Peak RAM", unit: " GB", digits: 2 },
  { key: "bytes", label: "Model size", unit: " MB", digits: 0 },
];
export function valueText(n, metric) {
  return Number.isFinite(n)
    ? n.toLocaleString("en", { maximumFractionDigits: metric.digits }) + metric.unit
    : "—";
}
export function sortBy(rows, metric) {
  return [...rows].sort((a, b) => {
    const x = a[metric.key],
      y = b[metric.key];
    if (!Number.isFinite(x)) return Number.isFinite(y) ? 1 : a.name.localeCompare(b.name);
    if (!Number.isFinite(y)) return -1;
    return (metric.high ? y - x : x - y) || a.name.localeCompare(b.name);
  });
}
export function desktopPicks(rows, metric) {
  const list = document.querySelector("#desktop-picks");
  document.querySelector("#desktop-criterion").textContent = "Ranked by " + metric.label;
  const top = sortBy(rows, metric)
    .filter((r) => Number.isFinite(r[metric.key]))
    .slice(0, 3);
  list.replaceChildren(
    ...top.map((row) => {
      const li = document.createElement("li"),
        name = document.createElement("a"),
        val = document.createElement("span");
      name.href = "#compare";
      name.textContent = row.name;
      name.onclick = () => {
        const highlight = document.querySelector("#highlight");
        highlight.value = row.id;
        highlight.dispatchEvent(new Event("change"));
      };
      val.textContent = valueText(row[metric.key], metric);
      li.append(name, val);
      return li;
    }),
  );
  if (!top.length) {
    const li = document.createElement("li");
    li.textContent = "No scores for this selection.";
    list.append(li);
  }
}
export function compareModels(rows, metric, selected, change) {
  const head = document.querySelector("#leaders thead"),
    body = document.querySelector("#leaders tbody");
  const columns = axes.some((a) => a.key === metric.key) ? axes : [...axes, metric];
  const tr = document.createElement("tr");
  for (const [i, title] of ["Model", ...columns.map((c) => c.label)].entries()) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = title;
    if (i > 0 && columns[i - 1].key === metric.key) {
      th.setAttribute("aria-sort", metric.high ? "descending" : "ascending");
      th.textContent += " " + (metric.high ? "↑" : "↓");
    }
    tr.append(th);
  }
  head.replaceChildren(tr);
  body.replaceChildren();
  for (const row of sortBy(rows, metric)) {
    const line = document.createElement("tr");
    line.classList.toggle("picked", row.id === selected);
    const th = document.createElement("th");
    th.scope = "row";
    const pick = document.createElement("button");
    pick.type = "button";
    pick.textContent = row.name;
    pick.setAttribute("aria-pressed", String(row.id === selected));
    pick.onclick = () => {
      change(row.id);
      body.querySelector(".picked button")?.focus({ preventScroll: true });
    };
    th.append(pick);
    line.append(th);
    for (const axis of columns) {
      const td = document.createElement("td");
      td.textContent = valueText(row[axis.key], axis);
      line.append(td);
    }
    body.append(line);
  }
  const svg = document.createElementNS(svgNS, "svg");
  svg.setAttribute("viewBox", "0 0 520 150");
  svg.setAttribute("role", "img");
  const active = rows.find((r) => r.id === selected);
  svg.setAttribute(
    "aria-label",
    "Relative ranks across five measures, best at the top. Highlighted: " + (active?.name ?? "none"),
  );
  function shape(tag, attrs, text, parent = svg) {
    const el = document.createElementNS(svgNS, tag);
    for (const [key, val] of Object.entries(attrs)) el.setAttribute(key, String(val));
    if (text != null) el.textContent = text;
    parent.append(el);
    return el;
  }
  const x = (i) => 45 + 107 * i;
  const ranks = axes.map((axis) => [
    ...new Set(
      sortBy(rows, axis)
        .map((r) => r[axis.key])
        .filter(Number.isFinite),
    ),
  ]);
  axes.forEach((axis, i) => {
    shape("line", { x1: x(i), x2: x(i), y1: 23, y2: 111, class: "axis" });
    shape("text", { x: x(i), y: 12, "text-anchor": "middle", class: "axis-label" }, axis.label);
    shape(
      "text",
      { x: x(i), y: 135, "text-anchor": "middle", class: "axis-value" },
      valueText(active?.[axis.key], axis),
    );
  });
  for (const row of [...rows].sort((a, b) => Number(a.id === selected) - Number(b.id === selected))) {
    const group = shape("g", { class: row.id === selected ? "line active" : "line" });
    shape("title", {}, row.name, group);
    let d = "",
      connected = false;
    axes.forEach((axis, i) => {
      const rank = ranks[i].indexOf(row[axis.key]);
      if (rank < 0) {
        connected = false;
        return;
      }
      const y = 23 + (88 * rank) / Math.max(1, ranks[i].length - 1);
      d += (connected ? " L" : " M") + x(i) + " " + y;
      connected = true;
      shape("circle", { cx: x(i), cy: y, r: row.id === selected ? 3.5 : 2 }, null, group);
    });
    if (d) shape("path", { d, fill: "none" }, null, group);
  }
  document.querySelector("#profile").replaceChildren(svg);
}

export function setupRoutes() {
  const grid = document.querySelector(".route-grid");
  const group = document.createElement("div");
  group.className = "route-tabs";
  group.setAttribute("role", "group");
  group.setAttribute("aria-label", "Choose a runtime");
  const panels = Array.from(grid.children);
  const buttons = panels.map((panel, i) => {
    const button = document.createElement("button");
    button.type = "button";
    panel.id = "route-" + i;
    button.setAttribute("aria-controls", panel.id);
    button.textContent = panel.querySelector("h3").textContent;
    button.onclick = () => select(i);
    group.append(button);
    return button;
  });
  function select(index) {
    buttons.forEach((b, i) => {
      b.setAttribute("aria-pressed", String(i === index));
      panels[i].classList.toggle("chosen", i === index);
    });
  }
  grid.before(group);
  grid.classList.add("interactive");
  select(0);
}
