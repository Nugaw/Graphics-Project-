import tkinter as tk
from tkinter import ttk, messagebox
import math
import sys

# ─────────────────────────────────────────────
#  MODE FILTER  (passed via --mode <name>)
# ─────────────────────────────────────────────
def _parse_mode():
    args = sys.argv[1:]
    if "--mode" in args:
        idx = args.index("--mode")
        if idx + 1 < len(args):
            return args[idx + 1].lower()
    return "all"

LAUNCH_MODE = _parse_mode()

MODE_SHAPES = {
    "lines":       ["line_dda", "line_bresenham"],
    "conics":      ["circle", "ellipse", "parabola", "hyperbola"],
    "polynomials": ["sine", "cosine", "exponential", "logarithmic", "polynomial"],
    "bezier":      ["bezier"],
    "all":         None,
}
MODE_TITLES = {
    "lines":       "Lines — DDA & Bresenham",
    "conics":      "Conics — Circle, Ellipse, Parabola, Hyperbola",
    "polynomials": "Polynomials, Waves & Growth",
    "bezier":      "Bezier Curve",
    "all":         "Interactive Algorithm Learner — Graph Plotter",
}
ALLOWED_SHAPES = MODE_SHAPES.get(LAUNCH_MODE, [])   # unknown mode → empty list, not "all"
if LAUNCH_MODE not in MODE_SHAPES:
    # Unrecognised --mode value: treat as "all" but warn
    import warnings
    warnings.warn(f"Unknown --mode '{LAUNCH_MODE}', defaulting to 'all'")
    LAUNCH_MODE = "all"
    ALLOWED_SHAPES = None

ALL_SHAPE_CATEGORIES = [
    ("Lines", [("DDA Line","line_dda","🔴"), ("Bresenham Line","line_bresenham","🟢")]),
    ("Conics", [("Circle (Midpoint)","circle","🟣"), ("Ellipse","ellipse","🟠"),
                ("Parabola","parabola","🟤"), ("Hyperbola","hyperbola","🔴")]),
    ("Waves",  [("Sine Wave","sine","🌊"), ("Cosine Wave","cosine","💠")]),
    ("Growth / Decay", [("Exponential e^x","exponential","🔵"), ("Logarithmic ln x","logarithmic","🔷")]),
    ("Polynomials", [("Polynomial","polynomial","🟩")]),
    ("Curves",  [("Bezier Curve","bezier","💜")]),
]

def get_visible_categories():
    if ALLOWED_SHAPES is None:
        return ALL_SHAPE_CATEGORIES
    result = []
    for cat_name, shapes in ALL_SHAPE_CATEGORIES:
        filtered = [(lbl, val, em) for lbl, val, em in shapes if val in ALLOWED_SHAPES]
        if filtered:
            result.append((cat_name, filtered))
    return result

SHAPE_COLORS = {
    "line_dda": "#f38ba8", "line_bresenham": "#a6e3a1",
    "circle": "#cba6f7",   "ellipse": "#fab387",
    "parabola": "#f5c2e7", "hyperbola": "#f38ba8",
    "sine": "#89dceb",     "cosine": "#74c7ec",
    "exponential": "#89b4fa", "logarithmic": "#94e2d5",
    "polynomial": "#a6e3a1",  "bezier": "#f5c2e7",
}

# ═══════════════════════════════════════════════════════════════
#  ALGORITHM STEP GENERATORS
#  Each returns list of step-dicts:
#    title   : short heading for the panel
#    calc    : multi-line string shown in the "Live Calculation" box
#    explain : one-line plain-English description
#    pixels  : all (x,y) points already plotted BEFORE this step
#    new_px  : the NEW point(s) computed IN this step  (shown yellow)
# ═══════════════════════════════════════════════════════════════

def gen_steps_dda(x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    n  = int(max(abs(dx), abs(dy)))
    xi = dx / n if n else 0
    yi = dy / n if n else 0
    steps = []
    steps.append({
        "title":   "Step 0 — Initialise",
        "calc":    (f"P1 = ({x1}, {y1})   P2 = ({x2}, {y2})\n"
                    f"Δx = {x2}-{x1} = {dx:.0f}\n"
                    f"Δy = {y2}-{y1} = {dy:.0f}\n"
                    f"steps = max(|Δx|,|Δy|) = {n}\n"
                    f"x_inc = {dx:.0f}/{n} = {xi:.4f}\n"
                    f"y_inc = {dy:.0f}/{n} = {yi:.4f}"),
        "explain": f"Δx={dx:.0f}, Δy={dy:.0f}, steps={n}.  x_inc={xi:.3f},  y_inc={yi:.3f}",
        "pixels":  [], "new_px": [],
    })
    x, y = float(x1), float(y1)
    done = []
    for i in range(n + 1):
        px, py = round(x), round(y)
        steps.append({
            "title":   f"Iteration {i}",
            "calc":    (f"i = {i}\n"
                        f"x_float = {x:.4f}  →  round = {px}\n"
                        f"y_float = {y:.4f}  →  round = {py}\n"
                        f"▶  plot({px}, {py})  ✔\n"
                        f"x = {x:.4f} + {xi:.4f} = {x+xi:.4f}\n"
                        f"y = {y:.4f} + {yi:.4f} = {y+yi:.4f}"),
            "explain": f"Plot pixel ({px}, {py}),  advance x by {xi:.3f}, y by {yi:.3f}",
            "pixels":  list(done),
            "new_px":  [(px, py)],
        })
        done.append((px, py))
        x += xi;  y += yi
    return steps


def gen_steps_bresenham(x1, y1, x2, y2):
    dx = abs(x2-x1);  dy = abs(y2-y1)
    xs = 1 if x1 < x2 else -1
    ys = 1 if y1 < y2 else -1
    x_driven = dx > dy
    major = dx if x_driven else dy
    axis_str = "X  (dx > dy)" if x_driven else "Y  (dy >= dx)"
    p_init   = 2*dy - dx if x_driven else 2*dx - dy

    steps = []
    steps.append({
        "title":   "Step 0 — Initialise",
        "calc":    (f"P1=({x1},{y1})  P2=({x2},{y2})\n"
                    f"dx=|{x2}-{x1}|={dx}   dy=|{y2}-{y1}|={dy}\n"
                    f"x_step={xs:+d}   y_step={ys:+d}\n"
                    f"Driving axis: {axis_str}\n"
                    f"p₀ = 2·{'dy' if x_driven else 'dx'} - {'dx' if x_driven else 'dy'}\n"
                    f"   = {2*(dy if x_driven else dx)} - {dx if x_driven else dy} = {p_init}"),
        "explain": f"dx={dx}, dy={dy}. Drive along {axis_str}. Initial p₀={p_init}.",
        "pixels":  [], "new_px": [],
    })

    px, py = x1, y1
    p      = p_init
    done   = []
    for i in range(int(major)+1):
        decision = "p≥0  → step minor axis" if p >= 0 else "p<0  → stay on major axis"
        new_pt   = (px, py)
        if x_driven:
            if p >= 0:
                p_next = p - 2*dx + 2*dy
                note   = f"p={p} - 2dx + 2dy = {p_next}"
            else:
                p_next = p + 2*dy
                note   = f"p={p} + 2dy = {p_next}"
            steps.append({
                "title":   f"Iteration {i}   x={px}",
                "calc":    (f"x={px},  y={py},  p={p}\n"
                            f"▶  plot({px}, {py})  ✔\n"
                            f"Decision: {decision}\n"
                            f"Update p:  {note}\n"
                            f"x += {xs:+d}  →  x = {px+xs}"),
                "explain": f"Plot ({px},{py}). p={p}: {decision}.",
                "pixels":  list(done), "new_px": [new_pt],
            })
            done.append(new_pt)
            if p >= 0: py += ys;  p = p - 2*dx + 2*dy
            else: p = p + 2*dy
            px += xs
        else:
            if p >= 0:
                p_next = p - 2*dy + 2*dx
                note   = f"p={p} - 2dy + 2dx = {p_next}"
            else:
                p_next = p + 2*dx
                note   = f"p={p} + 2dx = {p_next}"
            steps.append({
                "title":   f"Iteration {i}   y={py}",
                "calc":    (f"x={px},  y={py},  p={p}\n"
                            f"▶  plot({px}, {py})  ✔\n"
                            f"Decision: {decision}\n"
                            f"Update p:  {note}\n"
                            f"y += {ys:+d}  →  y = {py+ys}"),
                "explain": f"Plot ({px},{py}). p={p}: {decision}.",
                "pixels":  list(done), "new_px": [new_pt],
            })
            done.append(new_pt)
            if p >= 0: px += xs;  p = p - 2*dy + 2*dx
            else: p = p + 2*dx
            py += ys
    return steps


def gen_steps_circle(xc, yc, r):
    ri  = int(round(r))
    x, y = 0, ri
    p    = 1 - ri
    done = []

    def eight(xi, yi):
        return [(xc+xi,yc+yi),(xc-xi,yc+yi),(xc+xi,yc-yi),(xc-xi,yc-yi),
                (xc+yi,yc+xi),(xc-yi,yc+xi),(xc+yi,yc-xi),(xc-yi,yc-xi)]

    steps = [{
        "title":   "Step 0 — Initialise",
        "calc":    (f"Centre = ({xc}, {yc})   r = {r}\n"
                    f"Start point:  x=0,  y={ri}\n"
                    f"p₀ = 1 - r = 1 - {ri} = {1-ri}\n"
                    f"Use 8-fold symmetry:\n"
                    f"  (xc±x, yc±y)  and  (xc±y, yc±x)"),
        "explain": f"Start at (0, {ri}). p₀ = {1-ri}. 8-fold symmetry used.",
        "pixels":  [], "new_px": [],
    }]

    it = 0
    while x <= y:
        pts8 = eight(x, y)
        if p < 0:
            p_new  = p + 2*x + 1
            rule   = f"p<0  →  p = {p} + 2x+1 = {p} + {2*x+1} = {p_new},  y stays {y}"
        else:
            p_new  = p + 2*(x - y) + 1
            rule   = f"p≥0  →  p = {p} + 2(x-y)+1 = {p_new},  y → {y-1}"
            y -= 1

        steps.append({
            "title":   f"Iteration {it}   (x={x}, y={y})",
            "calc":    (f"x={x},  y={y},  p={p}\n"
                        f"8 symmetric points from (x,y):\n"
                        f"  ({xc}±{x}, {yc}±{y})  →  4 pts\n"
                        f"  ({xc}±{y}, {yc}±{x})  →  4 pts\n"
                        f"▶  plot {len(pts8)} pixels  ✔\n"
                        f"{rule}\n"
                        f"x += 1  →  x = {x+1}"),
            "explain": f"x={x}, y={y}: plot 8 pts by symmetry. {rule}",
            "pixels":  list(done), "new_px": pts8,
        })
        done.extend(pts8)
        p = p_new;  x += 1;  it += 1
    return steps


def gen_steps_ellipse(xc, yc, rx, ry):
    x, y   = 0, ry
    dx, dy = 0, 2*rx**2*y
    p1     = ry**2 - rx**2*ry + 0.25*rx**2
    done   = []

    def four(xi, yi):
        return [(xc+xi,yc+yi),(xc-xi,yc+yi),(xc+xi,yc-yi),(xc-xi,yc-yi)]

    steps = [{
        "title":   "Step 0 — Initialise",
        "calc":    (f"Centre=({xc},{yc})  rx={rx}  ry={ry}\n"
                    f"Start: x=0, y={ry}\n"
                    f"dx=0,  dy=2·rx²·ry = {int(2*rx**2*ry)}\n"
                    f"p1 = ry²-rx²·ry+0.25·rx²\n"
                    f"   = {ry**2:.1f}-{rx**2*ry:.1f}+{0.25*rx**2:.2f} = {p1:.2f}"),
        "explain": "Initialise. Start at (0, ry). Region 1 first.",
        "pixels":  [], "new_px": [],
    }]

    it = 0
    while dx < dy:
        pts4 = four(x, y)
        if p1 < 0:
            p1_new = p1 + dx + 2*ry**2
            note   = f"p1<0 → p1={p1:.2f}+dx+ry²={p1_new:.2f},  y stays"
        else:
            y -= 1;  dy -= 2*rx**2
            p1_new = p1 + dx - dy + ry**2
            note   = f"p1≥0 → y→{y},  p1={p1_new:.2f}"
        steps.append({
            "title":   f"Region 1 — iter {it}   (x={x}, y={y})",
            "calc":    (f"[Region 1:  dx < dy]\n"
                        f"x={x},  y={y},  p1={p1:.2f}\n"
                        f"4 pts: ({xc}±{x}, {yc}±{y})\n"
                        f"▶  plot {len(pts4)} pixels  ✔\n"
                        f"x++  dx+=2ry²\n"
                        f"{note}"),
            "explain": f"Region 1, iter {it}: plot 4 pts at (±{x},±{y}). {note}",
            "pixels":  list(done), "new_px": pts4,
        })
        done.extend(pts4)
        x += 1;  dx += 2*ry**2;  p1 = p1_new;  it += 1

    p2 = ry**2*(x+0.5)**2 + rx**2*(y-1)**2 - rx**2*ry**2
    it = 0
    while y >= 0:
        pts4 = four(x, y)
        if p2 > 0:
            p2_new = p2 + rx**2 - dy
            note   = f"p2>0 → x stays,  p2={p2_new:.2f}"
        else:
            x += 1;  dx += 2*ry**2
            p2_new = p2 + dx - dy + rx**2
            note   = f"p2≤0 → x→{x},  p2={p2_new:.2f}"
        steps.append({
            "title":   f"Region 2 — iter {it}   (x={x}, y={y})",
            "calc":    (f"[Region 2:  dx ≥ dy]\n"
                        f"x={x},  y={y},  p2={p2:.2f}\n"
                        f"4 pts: ({xc}±{x}, {yc}±{y})\n"
                        f"▶  plot {len(pts4)} pixels  ✔\n"
                        f"y--  dy-=2rx²\n"
                        f"{note}"),
            "explain": f"Region 2, iter {it}: plot 4 pts at (±{x},±{y}). {note}",
            "pixels":  list(done), "new_px": pts4,
        })
        done.extend(pts4)
        y -= 1;  dy -= 2*rx**2;  p2 = p2_new;  it += 1
    return steps


def gen_steps_parabola(a, h, k, rng):
    xs = [round(-rng + i*0.5, 2) for i in range(int(rng*2/0.5)+2) if round(-rng+i*0.5,2) <= rng]
    axis = h;  vx = round(a*(0)**2+k if h==0 else a*(h-h)**2+k, 3)
    steps = [{
        "title":   "Step 0 — Setup",
        "calc":    (f"y = a·(x-h)² + k\n"
                    f"a={a},  h={h},  k={k}\n"
                    f"Vertex = ({h}, {k})\n"
                    f"Opens {'↑  (a > 0)' if a>0 else '↓  (a < 0)'}\n"
                    f"x sweeps [{-rng}, {rng}] step=0.5"),
        "explain": f"Parabola y={a}(x-{h})²+{k}.  Vertex ({h},{k}).",
        "pixels":  [], "new_px": [],
    }]
    done = []
    for xi in xs:
        yi = round(a*(xi-h)**2 + k, 3)
        steps.append({
            "title":   f"x = {xi}",
            "calc":    (f"x = {xi}\n"
                        f"(x-h) = {xi}-{h} = {xi-h:.2f}\n"
                        f"(x-h)² = {(xi-h)**2:.4f}\n"
                        f"a·(x-h)² = {a}·{(xi-h)**2:.4f} = {a*(xi-h)**2:.4f}\n"
                        f"y = {a*(xi-h)**2:.4f} + {k} = {yi}\n"
                        f"▶  plot({xi}, {yi})  ✔"),
            "explain": f"x={xi}: y = {a}·({xi-h:.2f})² + {k} = {yi}",
            "pixels":  list(done), "new_px": [(xi, yi)],
        })
        done.append((xi, yi))
    return steps


def gen_steps_hyperbola(xc, yc, a, b, rng):
    steps = [{
        "title":   "Step 0 — Setup",
        "calc":    (f"(x-{xc})²/{a}² - (y-{yc})²/{b}² = 1\n"
                    f"Solve for y:  y = ±{b}·√(x²/{a}²-1)\n"
                    f"Right branch: x from +{a} to +{rng}\n"
                    f"Left  branch: x from -{a} to -{rng}\n"
                    f"Step = 0.5"),
        "explain": f"Hyperbola a={a}, b={b}, centre ({xc},{yc}).",
        "pixels":  [], "new_px": [],
    }]
    done = []
    for sign, label in [(1,"Right"), (-1,"Left")]:
        x = sign * a
        while sign * x <= rng:
            disc = x**2/a**2 - 1
            if disc >= 0:
                yo = round(b*math.sqrt(disc), 3)
                pts = [(round(x+xc,3), round(yo+yc,3)), (round(x+xc,3), round(-yo+yc,3))]
                steps.append({
                    "title":   f"{label} branch  x={round(x,2)}",
                    "calc":    (f"x = {round(x,2)}\n"
                                f"x²/a²-1 = {round(x,2)}²/{a}²-1 = {disc:.5f}\n"
                                f"√{disc:.4f} = {math.sqrt(disc):.5f}\n"
                                f"y = ±{b}·{math.sqrt(disc):.4f} = ±{yo}\n"
                                f"▶  plot({round(x+xc,2)}, +{yo})  ✔\n"
                                f"▶  plot({round(x+xc,2)}, -{yo})  ✔"),
                    "explain": f"{label} x={round(x,2)}: y=±{yo}",
                    "pixels":  list(done), "new_px": pts,
                })
                done.extend(pts)
            x += sign * 0.5
    return steps


def gen_steps_sine(amp, freq, phase, rng):
    xs = [round(-rng + i*0.5, 2) for i in range(int(rng*2/0.5)+2) if round(-rng+i*0.5,2) <= rng]
    steps = [{
        "title":   "Step 0 — Setup",
        "calc":    (f"y = A·sin(f·x + φ)\n"
                    f"A={amp}  (amplitude)\n"
                    f"f={freq}  (frequency)\n"
                    f"φ={phase:.4f} rad  (phase)\n"
                    f"Period T = 2π/f = {2*math.pi/freq:.3f}\n"
                    f"x sweeps [{-rng}, {rng}] step=0.5"),
        "explain": f"Sine: A={amp}, f={freq}, φ={phase:.3f}.",
        "pixels":  [], "new_px": [],
    }]
    done = []
    for xi in xs:
        arg = freq*xi + phase
        yi  = round(amp*math.sin(arg), 3)
        steps.append({
            "title":   f"x = {xi}",
            "calc":    (f"x = {xi}\n"
                        f"arg = f·x+φ = {freq}·{xi}+{phase:.3f}\n"
                        f"    = {arg:.4f} rad\n"
                        f"sin({arg:.3f}) = {math.sin(arg):.6f}\n"
                        f"y = {amp}·{math.sin(arg):.4f} = {yi}\n"
                        f"▶  plot({xi}, {yi})  ✔"),
            "explain": f"x={xi}: sin arg={math.sin(arg):.3f}, y={yi}",
            "pixels":  list(done), "new_px": [(xi, yi)],
        })
        done.append((xi, yi))
    return steps


def gen_steps_cosine(amp, freq, phase, rng):
    xs = [round(-rng + i*0.5, 2) for i in range(int(rng*2/0.5)+2) if round(-rng+i*0.5,2) <= rng]
    steps = [{
        "title":   "Step 0 — Setup",
        "calc":    (f"y = A·cos(f·x + φ)\n"
                    f"A={amp}  f={freq}  φ={phase:.4f}\n"
                    f"cos(0)=1  →  curve starts at PEAK\n"
                    f"Period T = 2π/{freq} = {2*math.pi/freq:.3f}"),
        "explain": f"Cosine: A={amp}, f={freq}, φ={phase:.3f}.",
        "pixels":  [], "new_px": [],
    }]
    done = []
    for xi in xs:
        arg = freq*xi + phase
        yi  = round(amp*math.cos(arg), 3)
        steps.append({
            "title":   f"x = {xi}",
            "calc":    (f"x = {xi}\n"
                        f"arg = {freq}·{xi}+{phase:.3f} = {arg:.4f} rad\n"
                        f"cos({arg:.3f}) = {math.cos(arg):.6f}\n"
                        f"y = {amp}·{math.cos(arg):.4f} = {yi}\n"
                        f"▶  plot({xi}, {yi})  ✔"),
            "explain": f"x={xi}: cos arg={math.cos(arg):.3f}, y={yi}",
            "pixels":  list(done), "new_px": [(xi, yi)],
        })
        done.append((xi, yi))
    return steps


def gen_steps_exponential(scale, sx, sy, rng):
    xs = [round(-rng + i*0.5, 2) for i in range(int(rng*2/0.5)+2) if round(-rng+i*0.5,2) <= rng]
    steps = [{
        "title":   "Step 0 — Setup",
        "calc":    (f"y = S·e^(x-sx) + sy\n"
                    f"S={scale}  sx={sx}  sy={sy}\n"
                    f"e ≈ 2.71828…\n"
                    f"e⁰=1,  e¹≈2.718,  e⁻¹≈0.368"),
        "explain": f"Exponential y={scale}·e^(x-{sx})+{sy}.",
        "pixels":  [], "new_px": [],
    }]
    done = []
    for xi in xs:
        try:
            ev = math.exp(xi-sx)
            yi = round(scale*ev + sy, 3)
            if abs(yi) > 200: continue
        except: continue
        steps.append({
            "title":   f"x = {xi}",
            "calc":    (f"x = {xi}\n"
                        f"x-sx = {xi}-{sx} = {xi-sx:.3f}\n"
                        f"e^{xi-sx:.3f} = {ev:.6f}\n"
                        f"y = {scale}·{ev:.4f}+{sy} = {yi}\n"
                        f"▶  plot({xi}, {yi})  ✔"),
            "explain": f"x={xi}: e^{xi-sx:.2f}={ev:.3f}, y={yi}",
            "pixels":  list(done), "new_px": [(xi, yi)],
        })
        done.append((xi, yi))
    return steps


def gen_steps_logarithmic(scale, sx, sy, rng):
    xs = [round(sx + 0.5 + i*0.5, 2) for i in range(int((rng-sx)/0.5)+2)
          if round(sx+0.5+i*0.5,2) <= rng]
    steps = [{
        "title":   "Step 0 — Setup",
        "calc":    (f"y = S·ln(x-sx) + sy\n"
                    f"S={scale}  sx={sx}  sy={sy}\n"
                    f"Domain: x > {sx}  (ln undefined ≤ 0)\n"
                    f"ln(1)=0,  ln(e)≈1,  ln(10)≈2.303"),
        "explain": f"Log y={scale}·ln(x-{sx})+{sy}. Domain: x>{sx}.",
        "pixels":  [], "new_px": [],
    }]
    done = []
    for xi in xs:
        if xi-sx <= 0: continue
        lv = math.log(xi-sx)
        yi = round(scale*lv + sy, 3)
        steps.append({
            "title":   f"x = {xi}",
            "calc":    (f"x = {xi}\n"
                        f"x-sx = {xi}-{sx} = {xi-sx:.3f}\n"
                        f"ln({xi-sx:.3f}) = {lv:.6f}\n"
                        f"y = {scale}·{lv:.4f}+{sy} = {yi}\n"
                        f"▶  plot({xi}, {yi})  ✔"),
            "explain": f"x={xi}: ln({xi-sx:.2f})={lv:.3f}, y={yi}",
            "pixels":  list(done), "new_px": [(xi, yi)],
        })
        done.append((xi, yi))
    return steps


def gen_steps_polynomial(a, b, c, rng):
    xs = [round(-rng + i*0.5, 2) for i in range(int(rng*2/0.5)+2) if round(-rng+i*0.5,2) <= rng]
    axis = -b/(2*a) if a != 0 else 0
    vy   = round(a*axis**2 + b*axis + c, 3)
    steps = [{
        "title":   "Step 0 — Setup",
        "calc":    (f"y = ax²+bx+c\n"
                    f"a={a},  b={b},  c={c}\n"
                    f"Axis of symmetry: x=-b/2a = {axis:.3f}\n"
                    f"Vertex: ({axis:.2f}, {vy})\n"
                    f"Opens {'↑' if a>0 else '↓'}"),
        "explain": f"Polynomial y={a}x²+{b}x+{c}. Vertex ({axis:.2f},{vy}).",
        "pixels":  [], "new_px": [],
    }]
    done = []
    for xi in xs:
        yi = round(a*xi**2 + b*xi + c, 3)
        steps.append({
            "title":   f"x = {xi}",
            "calc":    (f"x = {xi}\n"
                        f"ax² = {a}·{xi**2:.2f} = {a*xi**2:.3f}\n"
                        f"bx  = {b}·{xi} = {b*xi:.3f}\n"
                        f"c   = {c}\n"
                        f"y = {a*xi**2:.3f}+{b*xi:.3f}+{c} = {yi}\n"
                        f"▶  plot({xi}, {yi})  ✔"),
            "explain": f"x={xi}: {a}·{xi}²+{b}·{xi}+{c} = {yi}",
            "pixels":  list(done), "new_px": [(xi, yi)],
        })
        done.append((xi, yi))
    return steps


def gen_steps_bezier(p0x, p0y, p1x, p1y, p2x, p2y, p3x, p3y):
    steps = [{
        "title":   "Step 0 — Control Points",
        "calc":    (f"P0=({p0x},{p0y})  [start]\n"
                    f"P1=({p1x},{p1y})  [handle 1]\n"
                    f"P2=({p2x},{p2y})  [handle 2]\n"
                    f"P3=({p3x},{p3y})  [end]\n"
                    f"t ∈ [0,1], sample at t=0,0.05,…,1.0"),
        "explain": "4 control points defined. t=0→P0, t=1→P3.",
        "pixels":  [], "new_px": [],
    }]
    done = []
    for i in range(21):
        t  = round(i*0.05, 3)
        b0 = (1-t)**3;  b1 = 3*(1-t)**2*t
        b2 = 3*(1-t)*t**2;  b3 = t**3
        xi = round(b0*p0x + b1*p1x + b2*p2x + b3*p3x, 3)
        yi = round(b0*p0y + b1*p1y + b2*p2y + b3*p3y, 3)
        steps.append({
            "title":   f"t = {t:.2f}",
            "calc":    (f"t = {t:.3f}\n"
                        f"B0=(1-t)³        = {b0:.4f}\n"
                        f"B1=3(1-t)²·t     = {b1:.4f}\n"
                        f"B2=3(1-t)·t²     = {b2:.4f}\n"
                        f"B3=t³            = {b3:.4f}\n"
                        f"x={b0:.3f}·{p0x}+{b1:.3f}·{p1x}+{b2:.3f}·{p2x}+{b3:.3f}·{p3x}\n"
                        f"  = {xi}\n"
                        f"y={b0:.3f}·{p0y}+{b1:.3f}·{p1y}+{b2:.3f}·{p2y}+{b3:.3f}·{p3y}\n"
                        f"  = {yi}\n"
                        f"▶  plot({xi}, {yi})  ✔"),
            "explain": f"t={t:.2f}: basis ({b0:.3f},{b1:.3f},{b2:.3f},{b3:.3f}) → ({xi},{yi})",
            "pixels":  list(done), "new_px": [(xi, yi)],
        })
        done.append((xi, yi))
    return steps


# ═══════════════════════════════════════════════════════════════
#  MAIN APPLICATION CLASS
# ═══════════════════════════════════════════════════════════════
class AlgorithmLearner:
    def __init__(self, root):
        self.root = root
        self.root.title(f"🎓  {MODE_TITLES.get(LAUNCH_MODE, 'Algorithm Learner')}")
        self.root.geometry("1600x950")
        self.root.configure(bg='#1e1e2e')
        self.root.minsize(1200, 750)

        self.canvas_width  = 780
        self.canvas_height = 620
        self.origin_x = self.canvas_width  // 2
        self.origin_y = self.canvas_height // 2
        self.scale     = 20
        self.zoom_level = 1.0

        self.rotation_angle = 0
        self.reflect_x = False;  self.reflect_y = False
        self.scale_x   = 1.0;    self.scale_y   = 1.0
        self.pan_offset_x = 0;   self.pan_offset_y = 0
        self.drag_start_x = 0;   self.drag_start_y = 0
        self.is_dragging  = False

        self.algo_steps       = []
        self.current_step_idx = 0
        self.tooltip_win      = None

        self.BG_DARK  = '#1e1e2e';  self.BG_MED   = '#2a2a3e'
        self.BG_LIGHT = '#363654';  self.FG        = '#cdd6f4'
        self.ACCENT   = '#89b4fa';  self.GREEN     = '#a6e3a1'
        self.RED      = '#f38ba8';  self.YELLOW    = '#f9e2af'
        self.PURPLE   = '#cba6f7';  self.ORANGE    = '#fab387'
        self.TEAL     = '#94e2d5'

        visible = get_visible_categories()
        self._default_shape = visible[0][1][0][1] if visible else "line_dda"

        self.setup_styles()
        self.setup_ui()
        self.draw_axes()

    def setup_styles(self):
        s = ttk.Style();  s.theme_use('clam')
        s.configure('TLabel',       background=self.BG_MED, foreground=self.FG, font=('Segoe UI',10))
        s.configure('TRadiobutton', background=self.BG_MED, foreground=self.FG, font=('Segoe UI',9))
        s.map('TRadiobutton', background=[('active', self.BG_MED)],
                              foreground=[('selected', self.ACCENT)])

    def setup_ui(self):
        self.root.rowconfigure(1, weight=1)
        self.root.columnconfigure(0, weight=1)

        mode_color = {"lines":"#f38ba8","conics":"#cba6f7","polynomials":"#a6e3a1",
                      "bezier":"#f5c2e7","all":"#89b4fa"}.get(LAUNCH_MODE, "#89b4fa")

        # TITLE BAR
        tb = tk.Frame(self.root, bg='#13131f', height=46)
        tb.grid(row=0, column=0, sticky='ew');  tb.grid_propagate(False)
        tk.Label(tb, text=f"🎓  {MODE_TITLES.get(LAUNCH_MODE,'Algorithm Learner')}",
                 font=('Segoe UI',13,'bold'), bg='#13131f', fg=mode_color
                 ).pack(side=tk.LEFT, padx=16, pady=10)
        badge = LAUNCH_MODE.upper() if LAUNCH_MODE != "all" else "ALL MODES"
        tk.Label(tb, text=f"  {badge}  ", font=('Segoe UI',8,'bold'),
                 bg=mode_color, fg='#13131f', padx=4, pady=2).pack(side=tk.LEFT, pady=14)
        tk.Label(tb, text="CG & DS Visual Learning Tool",
                 font=('Segoe UI',9), bg='#13131f', fg='#585b70'
                 ).pack(side=tk.RIGHT, padx=16, pady=14)

        # BODY — 3 columns: left panel | centre (canvas+step) | right panel
        body = tk.Frame(self.root, bg=self.BG_DARK)
        body.grid(row=1, column=0, sticky='nsew', padx=6, pady=6)
        # centre column gets ALL spare width
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        # ── LEFT PANEL (fixed 210px) ─────────────
        self.left_panel = tk.Frame(body, bg=self.BG_MED, width=210)
        self.left_panel.grid(row=0, column=0, sticky='nsew', padx=(0,6))
        self.left_panel.grid_propagate(False)
        self.build_left_panel()

        # ── CENTRE: canvas (grows) + step panel (fixed height) ───
        centre = tk.Frame(body, bg=self.BG_DARK)
        centre.grid(row=0, column=1, sticky='nsew')
        centre.rowconfigure(0, weight=1)   # canvas row grows
        centre.rowconfigure(1, weight=0)   # step panel fixed
        centre.columnconfigure(0, weight=1)

        # Canvas wrapper — fills available space
        cw = tk.Frame(centre, bg=self.BG_DARK)
        cw.grid(row=0, column=0, sticky='nsew')
        cw.rowconfigure(0, weight=1)
        cw.columnconfigure(0, weight=1)

        # Canvas — NO fixed width/height; use sticky nsew to fill
        self.canvas = tk.Canvas(cw,
                                bg='#0d1117', bd=0, highlightthickness=2,
                                highlightbackground=mode_color, cursor='crosshair')
        self.canvas.grid(row=0, column=0, sticky='nsew')

        # coord bar below canvas
        cb = tk.Frame(cw, bg='#13131f', height=24)
        cb.grid(row=1, column=0, sticky='ew')
        cb.grid_propagate(False)
        self.coord_label = tk.Label(cb, text="🖱️ Hover a pixel to see coordinates",
                                    font=('Segoe UI',8), bg='#13131f', fg='#585b70')
        self.coord_label.pack(side=tk.LEFT, padx=10)
        self.pixel_count_label = tk.Label(cb, text="Pixels: 0",
                                          font=('Segoe UI',8,'bold'), bg='#13131f', fg=self.TEAL)
        self.pixel_count_label.pack(side=tk.RIGHT, padx=10)

        # Update canvas size tracking on resize
        self.canvas.bind("<Configure>", self._on_canvas_resize)

        self.build_step_panel(centre)

        # ── RIGHT PANEL (fixed 220px) ────────────
        self.right_panel = tk.Frame(body, bg=self.BG_MED, width=220)
        self.right_panel.grid(row=0, column=2, sticky='nsew', padx=(6,0))
        self.right_panel.grid_propagate(False)
        self.build_right_panel()

        self.canvas.bind("<ButtonPress-1>",   self.on_mouse_press)
        self.canvas.bind("<B1-Motion>",        self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_release)
        self.canvas.bind("<MouseWheel>",       self.on_mouse_wheel)
        self.canvas.bind("<Button-4>",         self.on_mouse_wheel)
        self.canvas.bind("<Button-5>",         self.on_mouse_wheel)
        self.canvas.bind("<Motion>",           self.on_mouse_move)

    def _on_canvas_resize(self, event):
        """Keep canvas_width/height in sync and redraw axes."""
        self.canvas_width  = event.width
        self.canvas_height = event.height
        self.origin_x = self.canvas_width  // 2
        self.origin_y = self.canvas_height // 2
        self.canvas.delete("all")
        self.draw_axes()
        if self.algo_steps:
            self._render_step()

    # ── LEFT PANEL ──────────────────────────────
    def build_left_panel(self):
        p = self.left_panel
        tk.Label(p, text="📐 Select Algorithm", font=('Segoe UI',9,'bold'),
                 bg=self.BG_MED, fg=self.ACCENT).pack(pady=(10,3), padx=8, anchor='w')
        tk.Frame(p, bg=self.ACCENT, height=1).pack(fill=tk.X, padx=8, pady=(0,4))

        self.shape_var = tk.StringVar(value=self._default_shape)
        sc = tk.Canvas(p, bg=self.BG_MED, highlightthickness=0)
        sb = ttk.Scrollbar(p, orient='vertical', command=sc.yview)
        sf = tk.Frame(sc, bg=self.BG_MED)
        sf.bind("<Configure>", lambda e: sc.configure(scrollregion=sc.bbox("all")))
        sc.create_window((0,0), window=sf, anchor='nw')
        sc.configure(yscrollcommand=sb.set)
        sc.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6,0))
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        r = 0
        for cat, shapes in get_visible_categories():
            tk.Label(sf, text=cat, font=('Segoe UI',7,'bold'),
                     bg=self.BG_MED, fg=self.YELLOW
                     ).grid(row=r, column=0, sticky='w', pady=(7 if r>0 else 0,1), padx=3)
            r += 1
            for txt, val, em in shapes:
                ttk.Radiobutton(sf, text=f"{em} {txt}", variable=self.shape_var,
                                value=val, command=self.on_shape_change
                                ).grid(row=r, column=0, sticky='w', padx=(12,2), pady=0)
                r += 1

        tk.Frame(p, bg=self.ACCENT, height=1).pack(fill=tk.X, padx=8, pady=(4,3))
        tk.Label(p, text="⚙️ Parameters", font=('Segoe UI',9,'bold'),
                 bg=self.BG_MED, fg=self.ACCENT).pack(pady=(2,2), padx=8, anchor='w')
        self.param_frame = tk.Frame(p, bg=self.BG_MED)
        self.param_frame.pack(fill=tk.X, padx=8)
        self.param_entries = {}
        self.update_parameters()

        tk.Frame(p, bg=self.ACCENT, height=1).pack(fill=tk.X, padx=8, pady=(4,3))
        br = tk.Frame(p, bg=self.BG_MED)
        br.pack(fill=tk.X, padx=8, pady=4)
        self._btn(br, "🎨 PLOT",  self.plot_shape,   self.ACCENT, 'white').pack(fill=tk.X, pady=1)
        self._btn(br, "🗑️ CLEAR", self.clear_canvas, self.RED,    'white').pack(fill=tk.X, pady=1)
        self._btn(br, "📏 AXES",  self.draw_axes,    self.TEAL,   '#1e1e2e').pack(fill=tk.X, pady=1)

    # ── STEP PANEL ──────────────────────────────
    def build_step_panel(self, parent):
        outer = tk.Frame(parent, bg='#13131f', height=185)
        outer.grid(row=1, column=0, sticky='ew', pady=(4,0))
        outer.grid_propagate(False)
        outer.columnconfigure(1, weight=1)

        # Nav column — compact buttons
        nav = tk.Frame(outer, bg='#13131f', width=100)
        nav.grid(row=0, column=0, sticky='ns', padx=6, pady=6)
        nav.grid_propagate(False)
        tk.Label(nav, text="Steps", font=('Segoe UI',8,'bold'),
                 bg='#13131f', fg=self.ACCENT, justify='center').pack(pady=(2,4))
        # nav buttons in a 2x2 grid for compactness
        nbf = tk.Frame(nav, bg='#13131f')
        nbf.pack(fill=tk.X)
        self._btn(nbf,"⏮",self.goto_first,'#45475a',self.YELLOW,padx=3,pady=2).grid(row=0,column=0,padx=1,pady=1,sticky='ew')
        self._btn(nbf,"◀",self.prev_step,'#45475a','white',padx=3,pady=2).grid(row=0,column=1,padx=1,pady=1,sticky='ew')
        self._btn(nbf,"▶",self.next_step,self.ACCENT,'white',padx=3,pady=2).grid(row=1,column=0,padx=1,pady=1,sticky='ew')
        self._btn(nbf,"⏭",self.goto_last,'#45475a',self.YELLOW,padx=3,pady=2).grid(row=1,column=1,padx=1,pady=1,sticky='ew')
        nbf.columnconfigure(0,weight=1); nbf.columnconfigure(1,weight=1)
        self.step_counter = tk.Label(nav, text="—", font=('Segoe UI',8,'bold'),
                                     bg='#13131f', fg=self.ACCENT)
        self.step_counter.pack(pady=(4,0))
        self.step_pct = tk.Label(nav, text="", font=('Segoe UI',7),
                                 bg='#13131f', fg='#585b70')
        self.step_pct.pack()

        # Content (2 columns: explanation LEFT, live calc RIGHT)
        content = tk.Frame(outer, bg='#0d1117')
        content.grid(row=0, column=1, sticky='nsew', padx=(0,6), pady=6)
        content.columnconfigure(0, weight=2)
        content.columnconfigure(1, weight=3)

        # LEFT: title + explain + dots
        lc = tk.Frame(content, bg='#0d1117')
        lc.grid(row=0, column=0, sticky='nsew', padx=(6,3), pady=4)

        self.step_title_lbl = tk.Label(lc, text="Press  🎨 PLOT  to begin",
                                       font=('Segoe UI',10,'bold'), bg='#0d1117',
                                       fg=self.YELLOW, anchor='w', wraplength=200)
        self.step_title_lbl.pack(fill=tk.X, pady=(0,3))

        self.step_explain_lbl = tk.Label(lc, text="",
                                         font=('Segoe UI',8), bg='#0d1117', fg=self.FG,
                                         anchor='w', wraplength=200, justify='left')
        self.step_explain_lbl.pack(fill=tk.X, pady=(0,5))

        self.dots_frame = tk.Frame(lc, bg='#0d1117')
        self.dots_frame.pack(fill=tk.X)

        # RIGHT: live calculation box
        rc = tk.Frame(content, bg='#0d1117')
        rc.grid(row=0, column=1, sticky='nsew', padx=(3,6), pady=4)

        hdr = tk.Frame(rc, bg='#0d1117')
        hdr.pack(fill=tk.X, pady=(0,2))
        tk.Label(hdr, text="📋 Live Calculation",
                 font=('Segoe UI',7,'bold'), bg='#0d1117', fg=self.TEAL).pack(side=tk.LEFT)
        tk.Label(hdr, text=" 🟡=new  🔵=plotted",
                 font=('Segoe UI',7), bg='#0d1117', fg='#585b70').pack(side=tk.LEFT)

        box = tk.Frame(rc, bg='#13131f', highlightthickness=1, highlightbackground='#45475a')
        box.pack(fill=tk.BOTH, expand=True)
        self.calc_lbl = tk.Label(box, text="", font=('Courier New',8),
                                 bg='#13131f', fg=self.GREEN,
                                 anchor='nw', justify='left', padx=6, pady=4,
                                 wraplength=280)
        self.calc_lbl.pack(fill=tk.BOTH, expand=True)

    # ── RIGHT PANEL ─────────────────────────────
    def build_right_panel(self):
        p = self.right_panel
        tk.Label(p, text="🔄 Transforms", font=('Segoe UI',9,'bold'),
                 bg=self.BG_MED, fg=self.ACCENT).pack(pady=(10,3), padx=10, anchor='w')
        tk.Frame(p, bg=self.ACCENT, height=1).pack(fill=tk.X, padx=10, pady=(0,6))

        self._transform_row(p,"🔍 Zoom",[
            ("+",lambda:self.zoom_in(),self.GREEN,'#1e1e2e'),
            ("−",lambda:self.zoom_out(),self.RED,'white'),
            ("⌂",lambda:self.reset_zoom(),self.ORANGE,'#1e1e2e')])
        self.zoom_lbl=tk.Label(p,text="100%",font=('Segoe UI',8,'bold'),bg=self.BG_MED,fg=self.ACCENT)
        self.zoom_lbl.pack(anchor='w',padx=22,pady=(0,4))

        self._transform_row(p,"🔄 Rotate",[
            ("↻15°",lambda:self.rotate(15),self.PURPLE,'white'),
            ("↺15°",lambda:self.rotate(-15),self.PURPLE,'white'),
            ("⌂",self.reset_rotation,self.ORANGE,'#1e1e2e')])
        self.rot_lbl=tk.Label(p,text="0°",font=('Segoe UI',8,'bold'),bg=self.BG_MED,fg=self.ACCENT)
        self.rot_lbl.pack(anchor='w',padx=22,pady=(0,4))

        self._transform_row(p,"📏 ScaleX",[
            ("X+",lambda:self.scale_shape(0.2,0),self.TEAL,'#1e1e2e'),
            ("X−",lambda:self.scale_shape(-0.2,0),self.TEAL,'#1e1e2e')])
        self._transform_row(p,"       Y",[
            ("Y+",lambda:self.scale_shape(0,0.2),'#89dceb','#1e1e2e'),
            ("Y−",lambda:self.scale_shape(0,-0.2),'#89dceb','#1e1e2e'),
            ("⌂",self.reset_scale,self.ORANGE,'#1e1e2e')])
        self.scale_lbl=tk.Label(p,text="X:1.0 Y:1.0",font=('Segoe UI',8,'bold'),bg=self.BG_MED,fg=self.ACCENT)
        self.scale_lbl.pack(anchor='w',padx=22,pady=(0,4))

        self._transform_row(p,"🪞 Reflect",[
            ("X-ax",self.toggle_reflect_x,'#f5c2e7','#1e1e2e'),
            ("Y-ax",self.toggle_reflect_y,'#f5c2e7','#1e1e2e')])
        self._btn(p,"⟳ Reset All",self.reset_all_transforms,
                  self.RED,'white').pack(fill=tk.X,padx=10,pady=(6,3))

        tk.Frame(p,bg='#45475a',height=1).pack(fill=tk.X,padx=10,pady=6)
        tk.Label(p,text="📊 Dashboard",font=('Segoe UI',9,'bold'),
                 bg=self.BG_MED,fg=self.YELLOW).pack(anchor='w',padx=10)
        self.dash_shape  = self._dash_row(p,"Shape")
        self.dash_pixels = self._dash_row(p,"Pixels")
        self.dash_zoom   = self._dash_row(p,"Zoom")
        self.dash_rotate = self._dash_row(p,"Angle")
        self.dash_scale  = self._dash_row(p,"Scale")
        self.dash_step   = self._dash_row(p,"Step")

        tk.Frame(p,bg='#45475a',height=1).pack(fill=tk.X,padx=10,pady=6)
        tk.Label(p,text="ℹ️ Tips",font=('Segoe UI',9,'bold'),bg=self.BG_MED,fg=self.YELLOW).pack(anchor='w',padx=10)
        tk.Label(p,
                 text=("• PLOT → Step 0 begins\n"
                       "• ▶ = next pixel added\n"
                       "• 🟡 Yellow = new pixel\n"
                       "• 🔵 Color = plotted\n"
                       "• Calc shows exact math\n"
                       "• Hover pixel = coords\n"
                       "• Scroll to zoom"),
                 font=('Segoe UI',8),bg=self.BG_MED,fg='#585b70',
                 justify='left').pack(anchor='w',padx=12,pady=(2,0))

    # ── HELPERS ─────────────────────────────────
    def _btn(self,parent,text,cmd,bg,fg,**kw):
        kw.setdefault('padx', 6)
        kw.setdefault('pady', 5)
        return tk.Button(parent,text=text,command=cmd,bg=bg,fg=fg,
                         font=('Segoe UI',9,'bold'),relief='flat',cursor='hand2',
                         activebackground=bg,**kw)

    def _transform_row(self,parent,label,buttons):
        f=tk.Frame(parent,bg=self.BG_MED); f.pack(fill=tk.X,padx=12,pady=2)
        tk.Label(f,text=label,font=('Segoe UI',9),bg=self.BG_MED,fg=self.FG,
                 width=10,anchor='w').pack(side=tk.LEFT)
        for txt,cmd,bg,fg in buttons:
            tk.Button(f,text=txt,command=cmd,bg=bg,fg=fg,
                      font=('Segoe UI',8,'bold'),relief='flat',cursor='hand2',
                      padx=5,pady=3).pack(side=tk.LEFT,padx=2)

    def _dash_row(self,parent,label):
        f=tk.Frame(parent,bg=self.BG_MED); f.pack(fill=tk.X,padx=12,pady=1)
        tk.Label(f,text=label+":",font=('Segoe UI',8),bg=self.BG_MED,fg='#585b70',
                 width=9,anchor='w').pack(side=tk.LEFT)
        val=tk.Label(f,text="—",font=('Segoe UI',8,'bold'),bg=self.BG_MED,fg=self.FG)
        val.pack(side=tk.LEFT)
        return val

    def update_dashboard(self):
        shape=self.shape_var.get()
        self.dash_shape.config(text=shape.replace("_"," ").title())
        total=0
        if self.algo_steps:
            s=self.algo_steps[self.current_step_idx]
            total=len(s["pixels"])+len(s["new_px"])
        self.dash_pixels.config(text=str(total))
        self.dash_zoom.config(text=f"{int(self.zoom_level*100)}%")
        self.dash_rotate.config(text=f"{int(self.rotation_angle)}°")
        self.dash_scale.config(text=f"X:{self.scale_x:.1f} Y:{self.scale_y:.1f}")
        n=len(self.algo_steps); i=self.current_step_idx
        self.dash_step.config(text=f"{i+1}/{n}" if n else "—")

    # ── PARAMETERS ──────────────────────────────
    def update_parameters(self):
        for w in self.param_frame.winfo_children(): w.destroy()
        self.param_entries.clear()
        shape=self.shape_var.get()
        if shape in ["line_dda","line_bresenham"]:
            params=[("x1","-10"),("y1","-5"),("x2","10"),("y2","5")]
        elif shape=="circle":
            params=[("Center X","0"),("Center Y","0"),("Radius","8")]
        elif shape=="ellipse":
            params=[("Center X","0"),("Center Y","0"),("Radius X","12"),("Radius Y","8")]
        elif shape=="parabola":
            params=[("a","1"),("h","0"),("k","0"),("Range","8")]
        elif shape=="hyperbola":
            params=[("Center X","0"),("Center Y","0"),("a","4"),("b","3"),("Range","12")]
        elif shape=="exponential":
            params=[("Scale","1"),("Shift X","0"),("Shift Y","0"),("Range","4")]
        elif shape=="logarithmic":
            params=[("Scale","3"),("Shift X","0"),("Shift Y","0"),("Range","12")]
        elif shape in ["sine","cosine"]:
            params=[("Amplitude","5"),("Frequency","1"),("Phase","0"),("Range","8")]
        elif shape=="polynomial":
            params=[("a (x²)","1"),("b (x)","0"),("c (constant)","0"),("Range","8")]
        elif shape=="bezier":
            params=[("P0x","-10"),("P0y","0"),("P1x","-5"),("P1y","8"),
                    ("P2x","5"),("P2y","8"),("P3x","10"),("P3y","0")]
        else: params=[]
        for i,(lbl,default) in enumerate(params):
            row,col=divmod(i,2)
            tk.Label(self.param_frame,text=f"{lbl}:",font=('Segoe UI',8),
                     bg=self.BG_MED,fg=self.FG).grid(row=row,column=col*2,sticky='e',padx=2,pady=2)
            e=tk.Entry(self.param_frame,width=7,font=('Segoe UI',9),
                       bg=self.BG_LIGHT,fg='white',insertbackground='white',
                       relief='flat',highlightthickness=1,
                       highlightbackground='#45475a',highlightcolor=self.ACCENT)
            e.insert(0,default)
            e.grid(row=row,column=col*2+1,sticky='w',padx=2,pady=2)
            self.param_entries[lbl]=e

    def on_shape_change(self):
        self.update_parameters()
        self.algo_steps=[]; self.current_step_idx=0
        self.step_title_lbl.config(text="Press  🎨 PLOT  to begin",fg=self.YELLOW)
        self.step_explain_lbl.config(text=""); self.calc_lbl.config(text="")
        self.step_counter.config(text="—"); self.step_pct.config(text="")
        for w in self.dots_frame.winfo_children(): w.destroy()

    # ── CANVAS CORE ─────────────────────────────
    def to_canvas_coords(self,x,y):
        W = self.canvas.winfo_width()  or self.canvas_width
        H = self.canvas.winfo_height() or self.canvas_height
        eff=self.scale*self.zoom_level
        ox=W//2+self.pan_offset_x; oy=H//2+self.pan_offset_y
        return int(ox+x*eff), int(oy-y*eff)

    def plot_pixel(self,x,y,color):
        W = self.canvas.winfo_width()  or self.canvas_width
        H = self.canvas.winfo_height() or self.canvas_height
        cx,cy=self.to_canvas_coords(x,y)
        if 0<=cx<W and 0<=cy<H:
            ps=max(2,int(3*self.zoom_level))
            item=self.canvas.create_rectangle(cx-ps,cy-ps,cx+ps,cy+ps,
                                              fill=color,outline='',tags='pixel')
            mx,my=round(x,2),round(y,2)
            self.canvas.tag_bind(item,'<Enter>',
                lambda e,a=mx,b=my,p=cx,q=cy: self.show_tooltip(e,a,b,p,q))
            self.canvas.tag_bind(item,'<Leave>',self.hide_tooltip)

    def apply_transformations(self,x,y):
        x*=self.scale_x; y*=self.scale_y
        if self.reflect_x: y=-y
        if self.reflect_y: x=-x
        if self.rotation_angle!=0:
            a=math.radians(self.rotation_angle)
            x,y=x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a)
        return x,y

    def draw_axes(self):
        W = self.canvas.winfo_width()  or self.canvas_width
        H = self.canvas.winfo_height() or self.canvas_height
        eff=self.scale*self.zoom_level
        ox=W//2+self.pan_offset_x; oy=H//2+self.pan_offset_y
        self.canvas.create_line(0,oy,W,oy,fill='#45475a',width=2)
        self.canvas.create_line(ox,0,ox,H,fill='#45475a',width=2)
        for i in range(-100,101):
            x=ox+i*eff; y=oy+i*eff
            if 0<=x<=W:
                self.canvas.create_line(x,0,x,H,fill='#1f1f2e',width=1)
            if 0<=y<=H:
                self.canvas.create_line(0,y,W,y,fill='#1f1f2e',width=1)
        step=max(1,int(5/self.zoom_level))
        for i in range(-40,41,step):
            if i==0: continue
            xp=ox+i*eff; yp=oy+i*eff
            if 0<=xp<=W:
                self.canvas.create_text(xp,oy+12,text=str(i),fill='#6c7086',font=('Segoe UI',7))
            if 0<=yp<=H:
                self.canvas.create_text(ox-16,yp,text=str(-i),fill='#6c7086',font=('Segoe UI',7))
        self.canvas.create_text(ox-12,oy+12,text='0',fill=self.ACCENT,font=('Segoe UI',7,'bold'))

    def clear_canvas(self):
        self.canvas.delete("all")
        self.algo_steps=[]; self.current_step_idx=0
        self.pixel_count_label.config(text="Pixels: 0")
        self.step_title_lbl.config(text="Press  🎨 PLOT  to begin",fg=self.YELLOW)
        self.step_explain_lbl.config(text=""); self.calc_lbl.config(text="")
        self.step_counter.config(text="—"); self.step_pct.config(text="")
        for w in self.dots_frame.winfo_children(): w.destroy()
        self.draw_axes()

    def redraw_canvas(self):
        self.canvas.delete("all"); self.draw_axes()
        if self.algo_steps: self._render_step()
        self.update_dashboard()

    # ── STEP NAVIGATION ─────────────────────────
    def next_step(self):
        if self.algo_steps and self.current_step_idx < len(self.algo_steps)-1:
            self.current_step_idx += 1; self._render_step()

    def prev_step(self):
        if self.algo_steps and self.current_step_idx > 0:
            self.current_step_idx -= 1; self._render_step()

    def goto_first(self):
        if self.algo_steps: self.current_step_idx=0; self._render_step()

    def goto_last(self):
        if self.algo_steps:
            self.current_step_idx=len(self.algo_steps)-1; self._render_step()

    def _render_step(self):
        if not self.algo_steps: return
        shape = self.shape_var.get()
        col   = SHAPE_COLORS.get(shape, self.ACCENT)
        step  = self.algo_steps[self.current_step_idx]
        n     = len(self.algo_steps)
        idx   = self.current_step_idx

        # Redraw canvas
        self.canvas.delete("all"); self.draw_axes()
        for x,y in step["pixels"]:
            tx,ty=self.apply_transformations(x,y); self.plot_pixel(tx,ty,col)
        for x,y in step["new_px"]:
            tx,ty=self.apply_transformations(x,y); self.plot_pixel(tx,ty,self.YELLOW)

        total=len(step["pixels"])+len(step["new_px"])
        self.pixel_count_label.config(text=f"Pixels: {total}")

        # Update step panel
        self.step_title_lbl.config(text=step["title"], fg=self.YELLOW)
        self.step_explain_lbl.config(text=step["explain"])
        self.calc_lbl.config(text=step["calc"])
        self.step_counter.config(text=f"{idx+1} / {n}")
        self.step_pct.config(text=f"{int((idx+1)/n*100)}% complete")

        # Progress dots
        for w in self.dots_frame.winfo_children(): w.destroy()
        dot_n  = min(n, 24)
        spacing= max(1, n//dot_n)
        for i in range(0, n, spacing):
            c = self.YELLOW if i==idx else (col if i<idx else '#45475a')
            tk.Label(self.dots_frame,text="●",font=('Segoe UI',8),
                     bg='#0d1117',fg=c).pack(side=tk.LEFT,padx=1)

        self.update_dashboard()

    # ── TOOLTIP ─────────────────────────────────
    def show_tooltip(self,event,mx,my,px,py):
        self.hide_tooltip(None)
        self.coord_label.config(text=f"📍  Math: ({mx},{my})   Canvas: ({px},{py})",fg=self.ACCENT)
        self.tooltip_win=tk.Toplevel(self.root)
        self.tooltip_win.wm_overrideredirect(True)
        self.tooltip_win.wm_geometry(f"+{event.x_root+14}+{event.y_root-30}")
        tk.Label(self.tooltip_win,text=f"({mx},{my})",font=('Segoe UI',9,'bold'),
                 bg='#181825',fg=self.YELLOW,padx=8,pady=4,relief='flat',
                 highlightthickness=1,highlightbackground='#45475a').pack()

    def hide_tooltip(self,event):
        if self.tooltip_win: self.tooltip_win.destroy(); self.tooltip_win=None
        self.coord_label.config(text="🖱️ Hover a pixel to see coordinates",fg='#585b70')

    def on_mouse_move(self,event):
        W = self.canvas.winfo_width()  or self.canvas_width
        H = self.canvas.winfo_height() or self.canvas_height
        eff=self.scale*self.zoom_level
        ox=W//2+self.pan_offset_x; oy=H//2+self.pan_offset_y
        mx=round((event.x-ox)/eff,2); my=round((oy-event.y)/eff,2)
        if not self.tooltip_win:
            self.coord_label.config(
                text=f"🖱️  x={mx},  y={my}",fg='#585b70')

    # ── MOUSE ────────────────────────────────────
    def on_mouse_press(self,event):
        self.drag_start_x=event.x; self.drag_start_y=event.y
        self.is_dragging=True; self.canvas.config(cursor='fleur')

    def on_mouse_drag(self,event):
        if self.is_dragging:
            self.pan_offset_x+=event.x-self.drag_start_x
            self.pan_offset_y+=event.y-self.drag_start_y
            self.drag_start_x=event.x; self.drag_start_y=event.y
            self.redraw_canvas()

    def on_mouse_release(self,event):
        self.is_dragging=False; self.canvas.config(cursor='crosshair')

    def on_mouse_wheel(self,event):
        if event.num==5 or event.delta<0: self.zoom_out()
        else: self.zoom_in()

    # ── TRANSFORMS ──────────────────────────────
    def zoom_in(self):
        self.zoom_level*=1.2; self.zoom_lbl.config(text=f"{int(self.zoom_level*100)}%")
        self.redraw_canvas()

    def zoom_out(self):
        self.zoom_level/=1.2; self.zoom_lbl.config(text=f"{int(self.zoom_level*100)}%")
        self.redraw_canvas()

    def reset_zoom(self):
        self.zoom_level=1.0; self.pan_offset_x=self.pan_offset_y=0
        self.zoom_lbl.config(text="100%"); self.redraw_canvas()

    def rotate(self,angle):
        self.rotation_angle=(self.rotation_angle+angle)%360
        self.rot_lbl.config(text=f"{int(self.rotation_angle)}°"); self.redraw_canvas()

    def reset_rotation(self):
        self.rotation_angle=0; self.rot_lbl.config(text="0°"); self.redraw_canvas()

    def scale_shape(self,dx,dy):
        self.scale_x=max(0.1,self.scale_x+dx); self.scale_y=max(0.1,self.scale_y+dy)
        self.scale_lbl.config(text=f"X:{self.scale_x:.1f}  Y:{self.scale_y:.1f}")
        self.redraw_canvas()

    def reset_scale(self):
        self.scale_x=self.scale_y=1.0
        self.scale_lbl.config(text="X:1.0  Y:1.0"); self.redraw_canvas()

    def toggle_reflect_x(self): self.reflect_x=not self.reflect_x; self.redraw_canvas()
    def toggle_reflect_y(self): self.reflect_y=not self.reflect_y; self.redraw_canvas()

    def reset_all_transforms(self):
        self.rotation_angle=0; self.reflect_x=self.reflect_y=False
        self.scale_x=self.scale_y=1.0; self.zoom_level=1.0
        self.pan_offset_x=self.pan_offset_y=0
        self.zoom_lbl.config(text="100%"); self.rot_lbl.config(text="0°")
        self.scale_lbl.config(text="X:1.0  Y:1.0"); self.redraw_canvas()

    # ── PLOT DISPATCHER ─────────────────────────
    def plot_shape(self):
        try:
            self.canvas.delete("all"); self.draw_axes()
            self.algo_steps=[]; self.current_step_idx=0
            shape=self.shape_var.get(); e=self.param_entries

            if shape=="line_dda":
                self.algo_steps=gen_steps_dda(
                    float(e["x1"].get()),float(e["y1"].get()),
                    float(e["x2"].get()),float(e["y2"].get()))
            elif shape=="line_bresenham":
                self.algo_steps=gen_steps_bresenham(
                    float(e["x1"].get()),float(e["y1"].get()),
                    float(e["x2"].get()),float(e["y2"].get()))
            elif shape=="circle":
                self.algo_steps=gen_steps_circle(
                    float(e["Center X"].get()),float(e["Center Y"].get()),float(e["Radius"].get()))
            elif shape=="ellipse":
                self.algo_steps=gen_steps_ellipse(
                    float(e["Center X"].get()),float(e["Center Y"].get()),
                    float(e["Radius X"].get()),float(e["Radius Y"].get()))
            elif shape=="parabola":
                self.algo_steps=gen_steps_parabola(
                    float(e["a"].get()),float(e["h"].get()),
                    float(e["k"].get()),float(e["Range"].get()))
            elif shape=="hyperbola":
                self.algo_steps=gen_steps_hyperbola(
                    float(e["Center X"].get()),float(e["Center Y"].get()),
                    float(e["a"].get()),float(e["b"].get()),float(e["Range"].get()))
            elif shape=="sine":
                self.algo_steps=gen_steps_sine(
                    float(e["Amplitude"].get()),float(e["Frequency"].get()),
                    float(e["Phase"].get()),float(e["Range"].get()))
            elif shape=="cosine":
                self.algo_steps=gen_steps_cosine(
                    float(e["Amplitude"].get()),float(e["Frequency"].get()),
                    float(e["Phase"].get()),float(e["Range"].get()))
            elif shape=="exponential":
                self.algo_steps=gen_steps_exponential(
                    float(e["Scale"].get()),float(e["Shift X"].get()),
                    float(e["Shift Y"].get()),float(e["Range"].get()))
            elif shape=="logarithmic":
                self.algo_steps=gen_steps_logarithmic(
                    float(e["Scale"].get()),float(e["Shift X"].get()),
                    float(e["Shift Y"].get()),float(e["Range"].get()))
            elif shape=="polynomial":
                self.algo_steps=gen_steps_polynomial(
                    float(e["a (x²)"].get()),float(e["b (x)"].get()),
                    float(e["c (constant)"].get()),float(e["Range"].get()))
            elif shape=="bezier":
                self.algo_steps=gen_steps_bezier(
                    float(e["P0x"].get()),float(e["P0y"].get()),
                    float(e["P1x"].get()),float(e["P1y"].get()),
                    float(e["P2x"].get()),float(e["P2y"].get()),
                    float(e["P3x"].get()),float(e["P3y"].get()))

            if self.algo_steps: self._render_step()
            self.update_dashboard()

        except ValueError as ex: messagebox.showerror("Invalid Input", str(ex))
        except Exception  as ex: messagebox.showerror("Error", str(ex))


def main():
    root = tk.Tk()
    AlgorithmLearner(root)
    root.mainloop()

if __name__ == "__main__":
    main()
