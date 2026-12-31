import { BufferGeometry, Float32BufferAttribute } from "three";
// Close both ends of each annular slice. Square perimeter samples include all corners.
export function sectionGeometry(radius, bore, depth, square) {
  const vertices = [];
  const point = (i, outer, z) => {
    const a = (2 * Math.PI * i) / 64,
      c = Math.cos(a),
      s = Math.sin(a);
    const scale = outer
      ? radius / (square ? Math.max(Math.abs(c), Math.abs(s)) : 1)
      : bore;
    return [c * scale, s * scale, z];
  };
  function quad(a, b, c, d) {
    vertices.push(...a, ...b, ...c, ...a, ...c, ...d);
  }
  for (let i = 0; i < 64; i++) {
    const A = point(i, true, 0),
      B = point(i + 1, true, 0),
      C = point(i + 1, false, 0),
      D = point(i, false, 0);
    const E = point(i, true, depth),
      F = point(i + 1, true, depth),
      G = point(i + 1, false, depth),
      H = point(i, false, depth);
    quad(A, D, C, B);
    quad(E, F, G, H);
    quad(A, B, F, E);
    quad(D, H, G, C);
  }
  const geo = new BufferGeometry();
  geo.setAttribute("position", new Float32BufferAttribute(vertices, 3));
  geo.computeVertexNormals();
  return geo;
}
