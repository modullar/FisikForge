"""Schematic 3D bracket for showing a change. NOT CAD: width, height and hole positions are invented.

Taken from the part data: sheet thickness, hole count, flange length, construction.
Units are millimetres. x is width, y is depth (out from the wall), z is height.
"""
import math

WIDTH, HEIGHT, DEPTH = 120.0, 90.0, 70.0
SAME = "#9aa5b1"
CHANGED = "#2e9e5b"
WELD = "#e8710a"
HOLE = "#1f2933"

BOX_FACES = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 4, 5), (0, 5, 1),
             (1, 5, 6), (1, 6, 2), (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)]
PRISM_FACES = [(0, 2, 1), (3, 4, 5), (0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 3), (2, 3, 5)]


def solid(name, color, vertices, faces):
    return {"name": name, "color": color, "vertices": vertices, "faces": faces}


def box(name, color, x, y, z):
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    corners = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
               (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return solid(name, color, corners, BOX_FACES)


def holes(count, y):
    """Hole markers on the mounting face, in two rows."""
    per_row = math.ceil(count / 2)
    found = []
    for i in range(count):
        row, column = divmod(i, per_row)
        cx = WIDTH * (column + 1) / (per_row + 1)
        cz = HEIGHT * (0.3 if row == 0 else 0.75)
        ring = [(cx + 4 * math.cos(a * math.pi / 8), y, cz + 4 * math.sin(a * math.pi / 8)) for a in range(16)]
        faces = [(16, a, (a + 1) % 16) for a in range(16)]
        found.append(solid(f"hole {i + 1}", HOLE, ring + [(cx, y, cz)], faces))
    return found


def build(part, change_ids=()):
    """Solids for the part after applying the given changes."""
    thickness = 2.0 if "thickness_3_to_2" in change_ids else float(part["thickness_mm"])
    bent = "gusset_to_bent_flange" in change_ids or part["construction"] != "welded gusset"
    sheet = CHANGED if "thickness_3_to_2" in change_ids else SAME
    model = [
        box("mounting face", sheet, (0, WIDTH), (0, thickness), (0, HEIGHT)),
        box("shelf", sheet, (0, WIDTH), (thickness, DEPTH), (0, thickness)),
    ]
    if bent:
        lip = float(part["flange_available_mm"])
        # One flange folded up along each side edge of the shelf (two bends). Each runs back to the
        # mounting face, so it braces the corner as the welded gusset did, with no weld.
        side = [(thickness, thickness), (DEPTH, thickness), (thickness, thickness + lip)]
        for label, x0 in (("left", 0.0), ("right", WIDTH - thickness)):
            model.append(solid(f"bent flange {lip:g} mm {label}", CHANGED,
                               [(x, y, z) for x in (x0, x0 + thickness) for y, z in side], PRISM_FACES))
    else:
        x0, x1 = WIDTH / 2 - thickness / 2, WIDTH / 2 + thickness / 2
        reach, rise = DEPTH * 0.8, HEIGHT * 0.6
        side = [(thickness, thickness), (reach, thickness), (thickness, rise)]
        model.append(solid("welded gusset", sheet,
                           [(x, y, z) for x in (x0, x1) for y, z in side], PRISM_FACES))
        model.append(box("weld on face", WELD, (x0 - 1.5, x1 + 1.5), (thickness, thickness + 3), (thickness, rise)))
        model.append(box("weld on shelf", WELD, (x0 - 1.5, x1 + 1.5), (thickness, reach), (thickness, thickness + 3)))
    return model + holes(part["holes"], thickness + 0.2)


def figure(model):
    import plotly.graph_objects as go

    traces = []
    for item in model:
        x, y, z = zip(*item["vertices"])
        i, j, k = zip(*item["faces"])
        traces.append(go.Mesh3d(x=x, y=y, z=z, i=i, j=j, k=k, color=item["color"], name=item["name"],
                                hoverinfo="name", flatshading=True))
    axis = {"visible": False}
    layout = go.Layout(
        height=380, margin={"l": 0, "r": 0, "t": 0, "b": 0},
        scene={"xaxis": axis, "yaxis": axis, "zaxis": axis, "aspectmode": "data",
               "camera": {"eye": {"x": 1.4, "y": 1.6, "z": 0.9}}},
    )
    return go.Figure(data=traces, layout=layout)
