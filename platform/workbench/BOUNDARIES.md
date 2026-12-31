# Solid boundary conditions

Select the support axis and minimum or maximum end. Both extrema require planar faces. The support is clamped for mechanics and held at left_K for heat. The other end receives the signed total force on load_axis (positive means positive global direction), or the second thermal boundary.

Traction weights nodal forces by incident triangle area. Nodal mode preserves the equal-force default. Convection uses right_K as ambient and film_W_m2K as film coefficient. Remaining thermal faces are insulated. For the 0.1 m bar at 45 W/(m K), 300 K support and 350 K ambient, a coefficient of 450 W/(m² K) gives 325 K at the exposed end.

These models assume homogeneous linear material and a single solid. Remove the added settings to restore the original X-axis conditions.
