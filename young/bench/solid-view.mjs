import { sectionGeometry } from "./section-geometry.mjs";
import * as T from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
export function solidView(host) {
  const renderer = new T.WebGLRenderer({ alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  host.append(renderer.domElement);
  const camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.001, 100);
  const controls = new OrbitControls(camera, renderer.domElement);
  const scene = new T.Scene(),
    body = new T.Group();
  scene.add(body, new T.HemisphereLight(0xffffff, 0x7494c1, 1.8));
  const lamp = new T.DirectionalLight(0xffffff, 2);
  lamp.position.set(1, 4, 2);
  scene.add(lamp);
  const grid = new T.GridHelper(2, 40, 0x45749e, 0x24415d);
  grid.position.y = -0.28;
  scene.add(grid);
  let ratio = 1;
  function paint() {
    if (host.clientWidth) renderer.render(scene, camera);
  }
  function fit() {
    controls.target.set(0, 0, 0);
    camera.position.set(-3, 2, 5);
    camera.zoom = 1;
    controls.update();
    resize();
  }
  function resize() {
    const w = host.clientWidth,
      h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h);
    const half = Math.max(0.68, ((0.26 + 0.55 * ratio) * w) / h);
    camera.left = -half;
    camera.right = half;
    camera.top = (half * h) / w;
    camera.bottom = -camera.top;
    camera.updateProjectionMatrix();
    paint();
  }
  new ResizeObserver(resize).observe(host);
  controls.addEventListener("change", paint);
  fit();
  function shape(d, x) {
    for (const m of body.children) {
      m.geometry.dispose();
      m.material.dispose();
    }
    body.clear();
    ratio = d.flange / d.length;
    const L = x.at(-1);
    for (let i = 1; i < x.length; i++) {
      const r = (i <= d.elements ? d.flange : d.diameter) / d.length / 2;
      const geo = sectionGeometry(
        r,
        d.bore / d.length / 2,
        (x[i] - x[i - 1]) / L,
        d.profile === "Square",
      );
      const m = new T.Mesh(
        geo,
        new T.MeshStandardMaterial({
          side: T.DoubleSide,
          metalness: 0.19,
          roughness: 0.4,
        }),
      );
      m.rotation.y = Math.PI / 2;
      m.position.x = x[i - 1] / L - 0.5;
      body.add(m);
    }
    resize();
  }
  const colors = [0x388bff, 0x5ad1db, 0xffbd6a].map((x) => new T.Color(x));
  return {
    shape,
    fit,
    update(u, base, span, wire) {
      body.children.forEach((m, i) => {
        const v =
            Math.min(1, Math.max(0, ((u[i] + u[i + 1]) * 0.5 - base) / span)) *
            2,
          j = v < 1 ? 0 : 1;
        m.material.color.copy(colors[j]).lerp(colors[j + 1], v - j);
        m.material.wireframe = wire;
      });
      paint();
    },
  };
}
