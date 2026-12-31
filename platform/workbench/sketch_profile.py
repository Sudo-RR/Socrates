"""Simple closed XY profiles, with an implicit final edge."""
import math


def validate(points):
    if not isinstance(points, list) or not 3 <= len(points) <= 48:
        raise ValueError("Use 3–48 vertices")
    for p in points:
        if not isinstance(p, list) or len(p) != 2 or any(
                type(v) not in (int, float) or not -10 <= v <= 10 for v in p):
            raise ValueError("Expected local XY coordinates within 10 m")

    def turn(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])

    edges = list(zip(points, points[1:]+points[:1]))
    for i, (a, b) in enumerate(edges):
        if math.dist(a, b) <= 1e-6 or abs(turn(points[i-1], a, b)) < 1e-12:
            raise ValueError("Remove short edges and collinear corners")
        for j, (c, d) in enumerate(edges[:i]):
            if j == i-1 or (j == 0 and i == len(edges)-1):
                continue
            if any(max(a[k], b[k]) < min(c[k], d[k]) or max(c[k], d[k]) < min(a[k], b[k])
                   for k in (0, 1)):
                continue
            if turn(a,b,c)*turn(a,b,d) <= 0 and turn(c,d,a)*turn(c,d,b) <= 0:
                raise ValueError("Profile intersects itself")
    return points
