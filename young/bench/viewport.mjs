import * as T from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { TransformControls } from "three/examples/jsm/controls/TransformControls.js";
import { GLTFExporter } from "three/examples/jsm/exporters/GLTFExporter.js";
import { typeOf } from "./assembly.mjs";

function model(e) {
  const g = new T.Group();
  g.name = e.id;
  g.userData = { label: e.label };
  g.position.fromArray(e.position);
  const steel = 0x91accb,
    body = 0x243b56,
    black = 0x0c1725,
    blue = 0x48caff;
  function draw(geo, color, x = 0, y = 0, z = 0, glass = false) {
    const m = new T.Mesh(
      geo,
      new T.MeshStandardMaterial({
        color,
        metalness: 0.38,
        roughness: 0.36,
        transparent: glass,
        opacity: glass ? 0.53 : 1,
      }),
    );
    m.position.set(x / 1000, y / 1000, z / 1000);
    g.add(m);
    return m;
  }
  const box = (x, y, z, c, ...p) =>
    draw(new T.BoxGeometry(x / 1000, y / 1000, z / 1000), c, ...p);
  const drum = (r, w, c, x = 0) => {
    const m = draw(
      new T.CylinderGeometry(r / 1000, r / 1000, w / 1000, 48),
      c,
      x,
    );
    m.rotation.z = Math.PI / 2;
  };
  switch (typeOf(e)) {
    case "laser":
      drum(25, 112, body, -4);
      for (let x = -52; x < 16; x += 7) drum(28, 3, steel, x);
      drum(20, 11, black, 54);
      drum(11, 2, blue, 59);
      break;
    case "slits":
      box(15, 110, 90, body);
      for (const z of [-8, 8]) box(2, 75, 3, blue, 8, 0, z);
      for (const y of [-48, 48]) box(2, 3, 80, steel, 8, y, 0);
      break;
    case "lens":
    case "filter": {
      const rim = draw(new T.TorusGeometry(0.045, 0.005, 12, 64), steel);
      rim.rotation.y = Math.PI / 2;
      const glass = draw(
        new T.SphereGeometry(0.044, 40, 24),
        typeOf(e) === "lens" ? 0x60ccff : 0x9b77ff,
        0,
        0,
        0,
        true,
      );
      glass.scale.x = typeOf(e) === "lens" ? 0.32 : 0.1;
      break;
    }
    case "sensor":
      box(60, 135, 120, body);
      box(3, 119, 106, black, -29);
      for (let i = -6; i <= 6; i++) box(2, 103, 3, 0x4385ad, -30, 0, i * 7);
      break;
    case "lowpass":
      box(130, 6, 88, 0x116955, 0, -14);
      for (let i = -3; i <= 3; i++) box(124, 1, 1, 0xe0b562, 0, -10, i * 10);
      box(47, 18, 22, 0xd6b48a, -26, 0);
      for (const x of [-42, -33, -22, -12]) box(3, 19, 23, black, x, 0);
      draw(new T.CylinderGeometry(0.016, 0.016, 0.028, 28), 0x3762a2, 32, 3);
      break;
    case "drive":
      box(100, 80, 80, body);
      box(70, 31, 3, 0x143543, -4, 10, 39);
      for (const x of [-25, 25])
        draw(new T.SphereGeometry(0.009), x < 0 ? 0xff895a : steel, x, -18, 31);
      break;
    case "scope":
      box(128, 92, 75, body);
      box(95, 72, 4, black, -10, 0, 36);
      for (let i = 0; i < 40; i++)
        box(2, 4, 2, blue, -49 + i * 2, 22 * Math.sin(i * 0.3), 39);
      for (const y of [-23, 0, 23])
        draw(new T.SphereGeometry(0.007), steel, 50, y, 32);
      break;
  }
  return g;
}
function dispose(group) {
  group.traverse((o) => {
    o.geometry?.dispose();
    o.material?.dispose();
  });
  group.clear();
}
export function viewport(host, select, move) {
  const renderer = new T.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  const canvas = renderer.domElement;
  host.append(canvas);
  const scene = new T.Scene(),
    camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.001, 100);
  const orbit = new OrbitControls(camera, canvas);
  const gizmo = new TransformControls(camera, canvas);
  gizmo.setSize(0.64);
  gizmo.setTranslationSnap(0.01);
  const pieces = new T.Group(),
    lines = new T.Group(),
    grid = new T.GridHelper(12, 120, 0x3c6084, 0x1c3550);
  grid.position.y = -0.11;
  scene.add(
    pieces,
    grid,
    lines,
    gizmo.getHelper(),
    new T.HemisphereLight(0xe9f7ff, 0x627d99, 2.4),
  );
  const sun = new T.DirectionalLight(0xf8fcff, 3);
  sun.position.set(-3, 5, 4);
  scene.add(sun);
  const rim = new T.DirectionalLight(0x5aafff, 3);
  rim.position.set(1, 2, -4);
  scene.add(rim);
  let dirty = false,
    span = 1.5,
    selected,
    project;
  function paint() {
    if (dirty) return;
    dirty = true;
    requestAnimationFrame(() => {
      dirty = false;
      if (host.clientWidth) renderer.render(scene, camera);
    });
  }
  function resize() {
    const w = host.clientWidth,
      h = host.clientHeight;
    if (!w || !h) return;
    const half = span / 2,
      vertical = (half * h) / w;
    renderer.setSize(w, h);
    Object.assign(camera, {
      left: -half,
      right: half,
      top: vertical,
      bottom: -vertical,
    });
    camera.updateProjectionMatrix();
    paint();
  }
  new ResizeObserver(resize).observe(host);
  function fit(top = false) {
    const bounds = new T.Box3().setFromObject(pieces);
    const center = bounds.getCenter(new T.Vector3());
    span = Math.max(0.55, bounds.getSize(new T.Vector3()).length() * 1.27);
    if (host.clientWidth)
      span = Math.max(
        span,
        ((bounds.max.y - bounds.min.y + 0.12) * host.clientWidth) /
          host.clientHeight,
      );
    camera.zoom = 1;
    camera.position
      .copy(center)
      .add(top ? new T.Vector3(0, 18, 0.001) : new T.Vector3(-6, 7, 16));
    orbit.target.copy(center);
    orbit.update();
    resize();
  }
  function paths() {
    dispose(lines);
    for (const l of project.links) {
      const ends = [l.from, l.to].map(
        (k) => pieces.getObjectByName(k.split(":")[0].slice(2)).position,
      );
      const dir = ends[1].clone().sub(ends[0]);
      if (!dir.length()) continue;
      const beam = new T.Mesh(
        new T.CylinderGeometry(0.002, 0.002, dir.length(), 12),
        new T.MeshBasicMaterial({ color: 0x59cdff }),
      );
      beam.position.copy(ends[0]).lerp(ends[1], 0.5);
      beam.quaternion.setFromUnitVectors(
        new T.Vector3(0, 1, 0),
        dir.normalize(),
      );
      lines.add(beam);
    }
  }
  function sync(p, id, frame) {
    project = p;
    selected = id;
    gizmo.detach();
    dispose(pieces);
    for (const e of p.entities) pieces.add(model(e));
    paths();
    if (id) gizmo.attach(pieces.getObjectByName(id));
    if (frame) fit();
    paint();
  }
  orbit.addEventListener("change", paint);
  gizmo.addEventListener("change", paint);
  gizmo.addEventListener("objectChange", () => {
    paths();
    paint();
  });
  gizmo.addEventListener("dragging-changed", (e) => {
    orbit.enabled = !e.value;
  });
  gizmo.addEventListener("mouseUp", () => {
    const id = selected,
      pos = gizmo.object.position.toArray().map((v) => Math.round(v * 1000));
    queueMicrotask(() => move(id, pos));
  });
  let start;
  canvas.addEventListener("pointerdown", (e) => {
    start = gizmo.dragging ? null : [e.clientX, e.clientY];
  });
  canvas.addEventListener("pointerup", (e) => {
    if (!start || Math.hypot(start[0] - e.clientX, start[1] - e.clientY) > 4)
      return;
    const r = canvas.getBoundingClientRect(),
      ray = new T.Raycaster();
    ray.setFromCamera(
      {
        x: (2 * (e.clientX - r.left)) / r.width - 1,
        y: 1 - (2 * (e.clientY - r.top)) / r.height,
      },
      camera,
    );
    const hit = ray.intersectObjects(pieces.children, true)[0];
    if (hit) select(hit.object.parent.name);
  });
  return {
    sync,
    fit,
    snap: (mm) => gizmo.setTranslationSnap(mm / 1000),
    export: async () => {
      const copy = new T.Group();
      for (const e of project.entities) copy.add(model(e));
      try {
        return await new GLTFExporter().parseAsync(copy, { binary: true });
      } finally {
        dispose(copy);
      }
    },
  };
}
