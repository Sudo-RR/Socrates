import { archive } from "./archive.mjs";
import { platePanel, plate } from "./plate.mjs";
import { viewport } from "./viewport.mjs";
import {
  catalog,
  part,
  typeOf,
  wire,
  editor,
  envelopePairs,
  opticalRail,
  netlist,
  template,
} from "./assembly.mjs";
const $ = (id) => document.getElementById(id);
function make(host, tag, text) {
  const e = document.createElement(tag);
  e.textContent = text;
  host.append(e);
  return e;
}
function save(name, data) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([data]));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
function button(parent, text, fn) {
  const b = make(parent, "button", text);
  b.type = "button";
  b.onclick = fn;
  return b;
}
export function designer(transfer) {
  const coupon = platePanel();
  $("geoA").onclick = () =>
    attempt(() => save("mount.geo", plate(coupon.values()).geo));
  const store = editor(),
    axes = ["X", "Y", "Z"],
    positions = new Map();
  let selected = "sensor_3",
    pending,
    view,
    index = 4;
  function notify(t = "") {
    $("msgA").textContent = t;
  }
  function attempt(fn) {
    try {
      notify();
      fn();
    } catch (e) {
      notify(e.message);
    }
  }
  function choose(id) {
    selected = id;
    render();
  }
  function update(id, pos) {
    attempt(() =>
      store.edit((p) => {
        p.entities.find((e) => e.id === id).position = pos.map((n) => n / 1000);
      }),
    );
    render();
  }
  function insert(type, copy) {
    attempt(() => {
      const p = store.get();
      while (p.entities.some((e) => e.id === type + "_" + index)) index++;
      const x = copy
        ? copy.position[0] * 1000
        : Math.max(-250, ...p.entities.map((e) => e.position[0] * 1000));
      const item = part(type, index++, Math.round(Math.min(5000, x + 250)));
      if (copy) {
        item.entity.position[1] = copy.position[1];
        item.entity.position[2] = copy.position[2];
      }
      store.edit((next) => {
        next.entities.push(item.entity);
        next.blocks.push(item.block);
      });
      choose(item.entity.id);
      view?.fit();
    });
  }
  for (const [key, [label]] of Object.entries(catalog))
    button($("catalogA"), label, () => insert(key)).dataset.add = key;
  for (const axis of axes) {
    const l = make($("xyzA"), "label", axis + " · mm"),
      input = make(l, "input", "");
    Object.assign(input, {
      type: "number",
      required: true,
      min: -5000,
      max: 5000,
      id: "pos" + axis,
    });
  }
  function graph(p) {
    const parent = $("graphA"),
      links = $("linksA");
    parent.replaceChildren();
    links.replaceChildren();
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    parent.append(svg);
    const loc = (id) => positions.get(id);
    let w = 520,
      h = 165;
    function route() {
      svg.replaceChildren();
      for (const l of p.links) {
        const [x, y] = loc(l.from.slice(2).split(":")[0]),
          [u, v] = loc(l.to.slice(2).split(":")[0]);
        const path = document.createElementNS(svg.namespaceURI, "path");
        path.setAttribute(
          "d",
          `M${x + 144} ${y + 55} C${x + 185} ${y + 55} ${u - 41} ${v + 55} ${u} ${v + 55}`,
        );
        path.setAttribute("stroke", "#52c0fa");
        path.setAttribute("stroke-width", 2);
        path.setAttribute("fill", "none");
        svg.append(path);
      }
    }
    $("wireState").textContent = pending
      ? "Choose input · reselect output to cancel"
      : p.links.length + " links";
    p.entities.forEach((e, i) => {
      const k = e.id,
        b = p.blocks[i],
        node = make(parent, "div", "");
      node.className = "aBlock" + (k === selected ? " active" : "");
      if (!loc(k))
        positions.set(k, [18 + 192 * (i % 3), 37 + 129 * Math.floor(i / 3)]);
      const at = loc(k);
      function place() {
        node.style.left = at[0] + "px";
        node.style.top = at[1] + "px";
        w = Math.max(w, at[0] + 164);
        h = Math.max(h, at[1] + 105);
        parent.style.width = w + "px";
        parent.style.height = h + "px";
        svg.setAttribute("width", w);
        svg.setAttribute("height", h);
      }
      place();
      const title = button(node, e.label, () => choose(k));
      title.className = "aTitle";
      let anchor;
      title.onpointerdown = (ev) => {
        title.setPointerCapture(ev.pointerId);
        anchor = [ev.clientX - at[0], ev.clientY - at[1]];
      };
      title.onpointermove = (ev) => {
        if (!anchor) return;
        at[0] = Math.min(1600, Math.max(0, ev.clientX - anchor[0]));
        at[1] = Math.min(1800, Math.max(0, ev.clientY - anchor[1]));
        place();
        route();
      };
      title.onlostpointercapture = () => (anchor = null);
      if (b.outputs.length) {
        const out = button(node, b.outputs[0].unit + " ◉", () => {
          notify();
          pending = pending === k ? null : k;
          graph(p);
        });
        out.className = "port outPort";
        out.setAttribute("aria-label", k + " output");
        out.setAttribute("aria-pressed", pending === k);
      }
      if (b.inputs.length) {
        const input = button(node, "◉ " + b.inputs[0].unit, () =>
          attempt(() => {
            if (pending) {
              const link = wire(pending, k);
              pending = null;
              graph(p);
              store.edit((q) => q.links.push(link));
            } else
              store.edit(
                (q) => (q.links = q.links.filter((l) => l.to !== b.id + ":in")),
              );
          }),
        );
        input.className = "port inPort";
        input.setAttribute("aria-label", k + " input");
      }
    });
    route();
    for (const l of p.links)
      button(
        links,
        l.from.slice(2, -4) + " → " + l.to.slice(2, -3) + " ×",
        () =>
          store.edit((q) => (q.links = q.links.filter((v) => v.to !== l.to))),
      );
  }
  function render(frame = false) {
    const p = store.get();
    if (!p.entities.some((e) => e.id === selected))
      selected = p.entities[0]?.id;
    if (!p.entities.some((e) => e.id === pending)) pending = null;
    const e = p.entities.find((e) => e.id === selected);
    $("treeA").replaceChildren();
    $("countA").textContent = p.entities.length + " / 32";
    const ruler = $("rulerA"),
      old = ruler.value;
    ruler.replaceChildren();
    for (const item of p.entities) {
      const b = button($("treeA"), item.label, () => choose(item.id));
      b.setAttribute("aria-pressed", selected === item.id);
      b.title = item.id;
      if (item !== e) make(ruler, "option", item.label).value = item.id;
    }
    if ([...ruler.options].some((o) => o.value === old)) ruler.value = old;
    ruler.onchange = () => {
      const to = p.entities.find((v) => v.id === ruler.value);
      $("lengthA").textContent = to
        ? Math.hypot(
            ...to.position.map((v, j) => 1000 * (v - e.position[j])),
          ).toFixed(2) + " mm"
        : "Select two parts";
    };
    ruler.onchange();
    const collisions = envelopePairs(p);
    $("collisionA").textContent = collisions.length
      ? "Envelope overlap · " +
        collisions.map((pair) => pair.join(" / ")).join(", ")
      : "No overlapping display envelopes";
    $("editA").hidden = !e;
    $("keyA").textContent = e?.id || "";
    $("sizeA").textContent = e
      ? "Envelope · " + catalog[typeOf(e)][4].join(" × ") + " mm"
      : "Add a part below";
    if (e) {
      $("labelA").value = e.label;
      axes.forEach(
        (axis, i) => ($("pos" + axis).value = Math.round(e.position[i] * 1000)),
      );
      $("editA").onsubmit = (ev) => {
        ev.preventDefault();
        attempt(() =>
          store.edit((q) => {
            const v = q.entities.find((item) => item.id === selected);
            v.label = $("labelA").value.trim();
            v.position = axes.map((a) => +$("pos" + a).value / 1000);
          }),
        );
      };
      $("deleteA").onclick = () =>
        store.edit((q) => {
          q.entities = q.entities.filter((v) => v.id !== selected);
          q.blocks = q.blocks.filter((b) => b.entity !== selected);
          q.links = q.links.filter(
            (l) =>
              !l.from.startsWith("b_" + selected + ":") &&
              !l.to.startsWith("b_" + selected + ":"),
          );
        });
      $("copyA").onclick = () => insert(typeOf(e), e);
    }
    let rail = null,
      rc = false,
      detail;
    try {
      rail = opticalRail(p);
      detail =
        "Young · " +
        rail +
        " mm rail. Studio retains its wavelength sweep, slit and pixel settings.";
    } catch (err) {
      detail = err.message;
    }
    try {
      netlist(p, 1, 1);
      rc = true;
      detail = "Ideal unloaded RC transfer · AC netlist only. No local solve.";
    } catch {}
    $("rcA").hidden = !rc;
    $("transferA").disabled = !rail;
    $("statusA").textContent = detail;
    $("transferA").onclick = () =>
      attempt(() => transfer(opticalRail(store.get())));
    graph(p);
    view?.sync(p, selected, frame);
  }
  $("rcA").onsubmit = (ev) => {
    ev.preventDefault();
    attempt(() =>
      save(
        "filter.cir",
        netlist(store.get(), +$("ohmA").value, +$("capA").value),
      ),
    );
  };
  store.subscribe(() => {
    notify();
    render();
  });
  $("undoA").onclick = () => store.undo();
  $("redoA").onclick = () => store.redo();
  function replace(p, layout = {}) {
    store.load(p);
    positions.clear();
    for (const [k, v] of Object.entries(layout)) positions.set(k, v);
    pending = null;
    selected = p.entities.at(-1)?.id;
    render(true);
  }
  $("newA").onclick = () => replace(template($("presetA").selectedIndex === 1));
  $("saveA").onclick = () =>
    attempt(() => {
      const project = store.get();
      const record = archive({
        format: "lab.assembly/1",
        project,
        layout: Object.fromEntries(
          project.entities.map((e) => [e.id, positions.get(e.id)]),
        ),
        resistance: +$("ohmA").value,
        capacitance: +$("capA").value,
        coupon: coupon.values(),
      });
      save("assembly.json", JSON.stringify(record, null, 2));
    });
  $("importA").onclick = () => $("fileA").click();
  $("fileA").onchange = async (ev) => {
    const file = ev.target.files[0];
    if (!file) return;
    try {
      if (file.size > 100000) throw Error("File exceeds 100 kB");
      const data = archive(JSON.parse(await file.text()));
      replace(data.project, data.layout);
      $("ohmA").value = data.resistance;
      $("capA").value = data.capacitance;
      coupon.set(data.coupon);
    } catch (err) {
      notify(err.message);
    } finally {
      ev.target.value = "";
    }
  };
  $("glbA").onclick = async () => {
    try {
      save("apparatus.glb", await view.export());
    } catch (err) {
      notify(err.message);
    }
  };
  $("isoA").onclick = () => view?.fit();
  $("topA").onclick = () => view?.fit(true);
  $("snapA").onchange = () => view?.snap(+$("snapA").value);
  try {
    view = viewport($("viewportA"), choose, update);
  } catch {
    $("viewportA").textContent =
      "3D unavailable · Edit coordinates in Properties.";
    for (const k of ["glbA", "isoA", "topA", "snapA"]) $(k).disabled = true;
  }
  render(true);
}
