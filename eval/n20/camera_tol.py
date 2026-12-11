"""v25's search gate at range Z: (row tolerance, column tolerance) in px (solution_v25/camera.py row_tol, params.CORRIDOR_HALF_M)."""
tol = lambda Z: (2 * 3.7 + 2.0 + 10572.0 * max(5.0, .03 * Z) / (Z * Z), 1.6 * 4655.0 / Z)
