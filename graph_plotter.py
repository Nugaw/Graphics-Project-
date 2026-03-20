"""
╔══════════════════════════════════════════════════════════════════╗
║   📊  Graph Plotter  —  Polynomials, Waves & Growth              ║
║   Desmos-style multi-equation graphing calculator                ║
║   Run:  python graph_plotter.py                                  ║
╚══════════════════════════════════════════════════════════════════╝
"""

import tkinter as tk
from tkinter import ttk, font as tkfont
import math, re, colorsys

# ─── PALETTE ──────────────────────────────────────────────────────
BG         = "#0f0f14"
PANEL_BG   = "#16161e"
PANEL_BRD  = "#2a2a3a"
GRID_MAJOR = "#1e1e2e"
GRID_MINOR = "#181820"
AXIS_COL   = "#383858"
TICK_COL   = "#888"
LABEL_COL  = "#666"
FG         = "#e8e8f0"
FG_DIM     = "#555566"
INPUT_BG   = "#1c1c28"
INPUT_FOCUS= "#252538"
ACCENT     = "#5b8def"

# 12 distinct curve colours (Desmos-inspired)
CURVE_COLORS = [
    "#e8504a",  # red
    "#4a90e8",  # blue
    "#2ecc71",  # green
    "#e8b84a",  # amber
    "#a855f7",  # purple
    "#06b6d4",  # cyan
    "#f97316",  # orange
    "#ec4899",  # pink
    "#14b8a6",  # teal
    "#84cc16",  # lime
    "#f43f5e",  # rose
    "#8b5cf6",  # violet
]

# ─── SAFE MATH EVALUATOR ──────────────────────────────────────────
SAFE_NAMES = {
    "sin": math.sin,  "cos": math.cos,  "tan": math.tan,
    "asin":math.asin, "acos":math.acos, "atan":math.atan,
    "sinh":math.sinh, "cosh":math.cosh, "tanh":math.tanh,
    "sqrt":math.sqrt, "cbrt":lambda x: math.copysign(abs(x)**(1/3),x),
    "abs": abs,       "log": math.log,  "log2":math.log2,
    "log10":math.log10, "exp":math.exp,
    "pi":  math.pi,   "e":   math.e,    "tau": math.tau,
    "ceil":math.ceil, "floor":math.floor, "round":round,
    "sign":lambda x: (1 if x>0 else -1 if x<0 else 0),
    "max": max,       "min": min,
}

def preprocess(expr: str) -> str:
    """Convert user-friendly syntax to Python math."""
    if not expr.strip():
        return ""
    e = expr.strip()
    # implicit multiply:  2x → 2*x,  3sin → 3*sin,  )(  →  )*(
    e = re.sub(r'(\d)([a-zA-Z(])', r'\1*\2', e)
    e = re.sub(r'([a-zA-Z\d])\(', lambda m: m.group(1)+'*(' if m.group(1) not in
               ('sin','cos','tan','asin','acos','atan','sinh','cosh','tanh',
                'sqrt','cbrt','abs','log','log2','log10','exp','ceil','floor',
                'round','sign','max','min') and m.group(1)[0].isdigit() else m.group(0), e)
    # ^ → **
    e = e.replace('^', '**')
    return e

def safe_eval(expr: str, x: float, params: dict) -> float | None:
    try:
        env = dict(SAFE_NAMES)
        env['x'] = x
        env.update(params)
        return float(eval(expr, {"__builtins__": {}}, env))
    except:
        return None

def safe_eval_xy(expr: str, x: float, y: float, params: dict) -> float | None:
    """Evaluate expression with both x and y available (for implicit curves)."""
    try:
        env = dict(SAFE_NAMES)
        env['x'] = x
        env['y'] = y
        env.update(params)
        return float(eval(expr, {"__builtins__": {}}, env))
    except:
        return None

def parse_equation(raw: str):
    """
    Accepts any of these forms and converts to ('y'|'x', expr_for_rhs):

      Explicit:
        y = f(x)          →  ('y', f(x))
        x = g(y)          →  ('x', g(y))

      General  LHS = RHS  (rearranged automatically):
        x^2 = y           →  ('y', x^2)          same as y = x^2
        y = x + 2         →  ('y', x+2)
        x + 2 = 1         →  ('y', ... implicit)  treated as y = x+2-1  [vertical line if only x]
        sin(x) = y        →  ('y', sin(x))
        x^2 + y^2 = 4     →  implicit (drawn by sampling; flagged as 'implicit')
        x^2 = y^2 - 1     →  implicit
        bare expr         →  ('y', expr)

    Returns:
      ('y',   expr_str)           y = expr(x)
      ('x',   expr_str)           x = expr(y)
      ('implicit', lhs, rhs)      general F(x,y)=G(x,y)  — drawn by sign-change
      None                        empty
    """
    s = raw.strip()
    if not s:
        return None

    # ── Split on the FIRST '=' not preceded/followed by '<', '>', '!'  ────
    # (ignore <= >= !=)
    eq_pos = None
    for i, ch in enumerate(s):
        if ch == '=' and i > 0 and s[i-1] not in '<>!' and \
           (i+1 >= len(s) or s[i+1] not in '='):
            eq_pos = i
            break

    if eq_pos is None:
        # No '=' — bare expression → y = expr
        return ('y', preprocess(s))

    lhs_raw = s[:eq_pos].strip()
    rhs_raw = s[eq_pos+1:].strip()
    lhs = lhs_raw.lower().strip()
    rhs = rhs_raw.lower().strip()

    # ── Simple explicit forms ───────────────────────────────────────
    # y = anything
    if lhs == 'y':
        return ('y', preprocess(rhs_raw))
    # anything = y
    if rhs == 'y':
        return ('y', preprocess(lhs_raw))
    # x = anything
    if lhs == 'x':
        return ('x', preprocess(rhs_raw))
    # anything = x
    if rhs == 'x':
        return ('x', preprocess(lhs_raw))

    # ── Detect if both sides contain 'y' ───────────────────────────
    def has_y(expr):
        return bool(re.search(r'\by\b', expr, re.IGNORECASE))
    def has_x(expr):
        return bool(re.search(r'\bx\b', expr, re.IGNORECASE))

    lhs_has_y = has_y(lhs_raw)
    rhs_has_y = has_y(rhs_raw)
    lhs_has_x = has_x(lhs_raw)
    rhs_has_x = has_x(rhs_raw)

    # If neither side has y → treat as y = lhs - rhs  (horizontal/slanted line)
    if not lhs_has_y and not rhs_has_y:
        # e.g. x + 2 = 1  →  y = 0  curve where x+2-1=0  → implicit or just solve for x
        # if only x present, it's a vertical line: x = const
        if lhs_has_x and not rhs_has_x:
            # x + 2 = 1  → x = 1-2 = -1  but we can't solve algebraically in general
            # Treat as implicit: lhs - rhs = 0
            return ('implicit', preprocess(lhs_raw), preprocess(rhs_raw))
        if rhs_has_x and not lhs_has_x:
            return ('implicit', preprocess(rhs_raw), preprocess(lhs_raw))
        # Both have x or neither does: implicit
        return ('implicit', preprocess(lhs_raw), preprocess(rhs_raw))

    # One side has y, other doesn't → rearrange to y = ...
    if lhs_has_y and not rhs_has_y:
        # lhs is just 'y' handled above; here it's something like '2y' or 'y+1'
        # Implicit: lhs - rhs = 0
        return ('implicit', preprocess(lhs_raw), preprocess(rhs_raw))
    if rhs_has_y and not lhs_has_y:
        return ('implicit', preprocess(rhs_raw), preprocess(lhs_raw))

    # Both have y → fully implicit
    return ('implicit', preprocess(lhs_raw), preprocess(rhs_raw))


# ─── SLIDER PARAMETER ─────────────────────────────────────────────
class Param:
    def __init__(self, name, value=1.0, lo=-10.0, hi=10.0):
        self.name  = name
        self.value = value
        self.lo    = lo
        self.hi    = hi


# ─── EQUATION ROW ─────────────────────────────────────────────────
class EqRow:
    idx = 0
    def __init__(self):
        EqRow.idx += 1
        self.id      = EqRow.idx
        self.raw     = ""
        self.parsed  = None   # ('y'|'x', expr_str)
        self.color   = CURVE_COLORS[(EqRow.idx - 1) % len(CURVE_COLORS)]
        self.visible = True
        self.error   = False
        # widget refs filled by UI
        self.frame   = None
        self.entry   = None
        self.dot_btn = None
        self.err_lbl = None


# ═══════════════════════════════════════════════════════════════════
#  MAIN APPLICATION
# ═══════════════════════════════════════════════════════════════════
class GraphPlotter:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("📊  Graph Plotter  —  Polynomials, Waves & Growth")
        root.geometry("1400x860")
        root.minsize(1000, 600)
        root.configure(bg=BG)

        # ── viewport state ──────────────────────
        self.cx   = 0.0   # centre x (math)
        self.cy   = 0.0   # centre y (math)
        self.scale= 60.0  # pixels per unit

        # ── data ────────────────────────────────
        self.equations: list[EqRow] = []
        self.params:    list[Param] = []

        # ── drag ────────────────────────────────
        self._drag_start   = None
        self._drag_cx      = 0.0
        self._drag_cy      = 0.0
        self._hover_cx     = None
        self._hover_cy     = None
        self._tooltip_win  = None

        self._build_ui()
        self._add_equation()   # start with one blank row
        self.root.after(50, self._redraw)

    # ═══════════════════════════════════════════
    #  UI CONSTRUCTION
    # ═══════════════════════════════════════════
    def _build_ui(self):
        root = self.root
        root.rowconfigure(0, weight=1)
        root.columnconfigure(1, weight=1)

        # ── TITLE BAR ───────────────────────────
        tb = tk.Frame(root, bg="#0a0a10", height=44)
        tb.grid(row=0, column=0, columnspan=2, sticky="ew")
        tb.grid_propagate(False)
        root.rowconfigure(0, weight=0)
        root.rowconfigure(1, weight=1)

        tk.Label(tb, text="📊", font=("Segoe UI Emoji",16),
                 bg="#0a0a10", fg=ACCENT).pack(side=tk.LEFT, padx=(16,6), pady=8)
        tk.Label(tb, text="Graph Plotter",
                 font=("Georgia",14,"bold"), bg="#0a0a10", fg=FG).pack(side=tk.LEFT)
        tk.Label(tb, text="  Polynomials · Waves · Growth",
                 font=("Segoe UI",9), bg="#0a0a10", fg=FG_DIM).pack(side=tk.LEFT, padx=8)

        # zoom controls in title bar
        zoom_f = tk.Frame(tb, bg="#0a0a10")
        zoom_f.pack(side=tk.RIGHT, padx=12)
        for txt, cmd in [("−", self._zoom_out), ("⌂", self._reset_view), ("+", self._zoom_in)]:
            tk.Button(zoom_f, text=txt, command=cmd,
                      bg=PANEL_BRD, fg=FG, font=("Segoe UI",11,"bold"),
                      relief="flat", cursor="hand2", padx=10, pady=2,
                      activebackground=ACCENT, activeforeground="#fff"
                      ).pack(side=tk.LEFT, padx=2, pady=6)

        # ── LEFT PANEL ──────────────────────────
        self.left = tk.Frame(root, bg=PANEL_BG, width=320)
        self.left.grid(row=1, column=0, sticky="nsew")
        self.left.grid_propagate(False)
        self.left.rowconfigure(2, weight=1)

        # header
        hdr = tk.Frame(self.left, bg=PANEL_BG, height=42)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="Equations", font=("Georgia",12,"bold"),
                 bg=PANEL_BG, fg=FG).pack(side=tk.LEFT, padx=14, pady=10)
        self._add_btn = tk.Button(hdr, text="+ Add",
                                   command=self._add_equation,
                                   bg=ACCENT, fg="white",
                                   font=("Segoe UI",9,"bold"),
                                   relief="flat", cursor="hand2",
                                   padx=10, pady=3,
                                   activebackground="#7aabff")
        self._add_btn.pack(side=tk.RIGHT, padx=10, pady=8)

        tk.Frame(self.left, bg=PANEL_BRD, height=1).pack(fill=tk.X)

        # scrollable equation list
        eq_outer = tk.Frame(self.left, bg=PANEL_BG)
        eq_outer.pack(fill=tk.BOTH, expand=True)

        self.eq_canvas = tk.Canvas(eq_outer, bg=PANEL_BG, highlightthickness=0)
        eq_sb = ttk.Scrollbar(eq_outer, orient='vertical', command=self.eq_canvas.yview)
        self.eq_list = tk.Frame(self.eq_canvas, bg=PANEL_BG)
        self.eq_list.bind("<Configure>",
            lambda e: self.eq_canvas.configure(scrollregion=self.eq_canvas.bbox("all")))
        self.eq_canvas.create_window((0,0), window=self.eq_list, anchor='nw')
        self.eq_canvas.configure(yscrollcommand=eq_sb.set)
        self.eq_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        eq_sb.pack(side=tk.RIGHT, fill=tk.Y)

        # ── PARAMETER SECTION ──────────────────
        tk.Frame(self.left, bg=PANEL_BRD, height=1).pack(fill=tk.X)

        param_hdr = tk.Frame(self.left, bg=PANEL_BG, height=36)
        param_hdr.pack(fill=tk.X)
        tk.Label(param_hdr, text="Sliders", font=("Georgia",11,"bold"),
                 bg=PANEL_BG, fg=FG).pack(side=tk.LEFT, padx=14, pady=6)
        tk.Button(param_hdr, text="+ Slider",
                  command=self._add_slider,
                  bg=PANEL_BRD, fg=FG,
                  font=("Segoe UI",8,"bold"),
                  relief="flat", cursor="hand2", padx=8, pady=2,
                  activebackground=ACCENT
                  ).pack(side=tk.RIGHT, padx=8, pady=5)

        self.param_frame = tk.Frame(self.left, bg=PANEL_BG)
        self.param_frame.pack(fill=tk.X, padx=8, pady=4)

        # ── CANVAS ──────────────────────────────
        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0, cursor="crosshair")
        self.canvas.grid(row=1, column=1, sticky="nsew")

        # vertical divider
        tk.Frame(root, bg=PANEL_BRD, width=1).grid(row=1, column=0,
                                                     sticky="nse", padx=(319,0))

        # coord readout
        self.coord_lbl = tk.Label(root, text="",
                                   font=("Courier New",9), bg="#0a0a10",
                                   fg=FG_DIM, padx=8, pady=2)
        self.coord_lbl.place(relx=1.0, rely=1.0, anchor="se")

        # ── MOUSE BINDINGS ──────────────────────
        self.canvas.bind("<Configure>",        lambda e: self._redraw())
        self.canvas.bind("<ButtonPress-1>",    self._drag_start_cb)
        self.canvas.bind("<B1-Motion>",        self._drag_move_cb)
        self.canvas.bind("<ButtonRelease-1>",  self._drag_end_cb)
        self.canvas.bind("<MouseWheel>",       self._wheel_cb)
        self.canvas.bind("<Button-4>",         self._wheel_cb)
        self.canvas.bind("<Button-5>",         self._wheel_cb)
        self.canvas.bind("<Motion>",           self._motion_cb)
        self.canvas.bind("<Leave>",            self._canvas_leave)

    # ═══════════════════════════════════════════
    #  EQUATION ROWS
    # ═══════════════════════════════════════════
    def _add_equation(self, text=""):
        eq = EqRow()
        self.equations.append(eq)
        self._build_eq_row(eq, text)
        if text:
            eq.raw = text
            eq.parsed = parse_equation(text)
            self._redraw()

    def _build_eq_row(self, eq: EqRow, text=""):
        row = tk.Frame(self.eq_list, bg=PANEL_BG,
                       highlightthickness=1, highlightbackground=PANEL_BRD)
        row.pack(fill=tk.X, padx=8, pady=4)
        eq.frame = row

        # colour dot / visibility toggle
        dot = tk.Button(row, bg=eq.color, width=2, height=1,
                        relief="flat", cursor="hand2",
                        command=lambda e=eq: self._toggle_visibility(e))
        dot.pack(side=tk.LEFT, padx=(8,6), pady=8)
        eq.dot_btn = dot

        # text entry
        entry = tk.Entry(row, bg=INPUT_BG, fg=FG,
                         insertbackground=FG,
                         font=("Courier New", 12),
                         relief="flat",
                         highlightthickness=1,
                         highlightbackground=PANEL_BRD,
                         highlightcolor=eq.color)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=6)
        entry.insert(0, text)
        eq.entry = entry

        # delete button
        del_btn = tk.Button(row, text="×", bg=PANEL_BG, fg=FG_DIM,
                            font=("Segoe UI",12,"bold"),
                            relief="flat", cursor="hand2", padx=6,
                            activeforeground=CURVE_COLORS[0],
                            command=lambda e=eq: self._remove_equation(e))
        del_btn.pack(side=tk.RIGHT, pady=6)

        # error label
        err = tk.Label(row, text="", font=("Segoe UI",7),
                       bg=PANEL_BG, fg="#e85050", anchor="w")
        err.pack(fill=tk.X, padx=8, pady=(0,3))
        eq.err_lbl = err

        # bindings
        entry.bind("<KeyRelease>", lambda e, eq=eq: self._on_eq_change(eq))
        entry.bind("<FocusIn>",    lambda e, eq=eq: self._eq_focus_in(eq))
        entry.bind("<FocusOut>",   lambda e, eq=eq: self._eq_focus_out(eq))

        self.eq_canvas.update_idletasks()
        self.eq_canvas.configure(scrollregion=self.eq_canvas.bbox("all"))

    def _on_eq_change(self, eq: EqRow):
        eq.raw    = eq.entry.get()
        eq.parsed = parse_equation(eq.raw)
        eq.error  = False
        if eq.err_lbl:
            eq.err_lbl.config(text="")
        self._redraw()

    def _eq_focus_in(self, eq: EqRow):
        if eq.entry:
            eq.entry.config(highlightbackground=eq.color, highlightthickness=2,
                            bg=INPUT_FOCUS)

    def _eq_focus_out(self, eq: EqRow):
        if eq.entry:
            eq.entry.config(highlightbackground=PANEL_BRD, highlightthickness=1,
                            bg=INPUT_BG)

    def _remove_equation(self, eq: EqRow):
        if eq.frame:
            eq.frame.destroy()
        self.equations.remove(eq)
        if not self.equations:
            self._add_equation()
        self._redraw()

    def _toggle_visibility(self, eq: EqRow):
        eq.visible = not eq.visible
        if eq.dot_btn:
            eq.dot_btn.config(bg=eq.color if eq.visible else PANEL_BRD)
        self._redraw()

    # ═══════════════════════════════════════════
    #  SLIDERS
    # ═══════════════════════════════════════════
    def _add_slider(self, name=None, value=1.0):
        # auto-name: a, b, c, …
        used = {p.name for p in self.params}
        if name is None:
            for ch in "abcdfghijklmnopqrstuvwxyz":
                if ch not in used:
                    name = ch; break
        if name is None:
            return
        p = Param(name, value)
        self.params.append(p)
        self._build_slider_row(p)
        self._redraw()

    def _build_slider_row(self, p: Param):
        row = tk.Frame(self.param_frame, bg=PANEL_BG)
        row.pack(fill=tk.X, pady=3)

        # name label
        tk.Label(row, text=p.name, font=("Courier New",11,"bold"),
                 bg=PANEL_BG, fg=ACCENT, width=3).pack(side=tk.LEFT)

        # value display
        val_lbl = tk.Label(row, text=f"{p.value:.3f}",
                           font=("Courier New",9), bg=PANEL_BG, fg=FG, width=8)
        val_lbl.pack(side=tk.LEFT)

        # range entries
        tk.Label(row, text="[", font=("Segoe UI",9), bg=PANEL_BG, fg=FG_DIM).pack(side=tk.LEFT)
        lo_e = tk.Entry(row, width=5, font=("Courier New",8),
                        bg=INPUT_BG, fg=FG, insertbackground=FG,
                        relief="flat", highlightthickness=0)
        lo_e.insert(0, str(int(p.lo)))
        lo_e.pack(side=tk.LEFT, padx=1)
        tk.Label(row, text=",", font=("Segoe UI",9), bg=PANEL_BG, fg=FG_DIM).pack(side=tk.LEFT)
        hi_e = tk.Entry(row, width=5, font=("Courier New",8),
                        bg=INPUT_BG, fg=FG, insertbackground=FG,
                        relief="flat", highlightthickness=0)
        hi_e.insert(0, str(int(p.hi)))
        hi_e.pack(side=tk.LEFT, padx=1)
        tk.Label(row, text="]", font=("Segoe UI",9), bg=PANEL_BG, fg=FG_DIM).pack(side=tk.LEFT)

        # delete
        tk.Button(row, text="×", bg=PANEL_BG, fg=FG_DIM,
                  font=("Segoe UI",10,"bold"), relief="flat", cursor="hand2",
                  command=lambda: self._remove_slider(p, row)
                  ).pack(side=tk.RIGHT, padx=4)

        # slider
        slider_row = tk.Frame(self.param_frame, bg=PANEL_BG)
        slider_row.pack(fill=tk.X, pady=(0,4))

        def _update_range():
            try:
                p.lo = float(lo_e.get())
                p.hi = float(hi_e.get())
                sl.config(from_=p.lo*100, to=p.hi*100)
            except: pass

        def _on_slide(v):
            p.value = float(v)/100
            val_lbl.config(text=f"{p.value:.3f}")
            self._redraw()

        sl = tk.Scale(slider_row, from_=int(p.lo*100), to=int(p.hi*100),
                      orient=tk.HORIZONTAL, resolution=1,
                      bg=PANEL_BG, fg=FG, troughcolor=PANEL_BRD,
                      highlightthickness=0, bd=0,
                      sliderrelief="flat", sliderlength=16,
                      activebackground=ACCENT,
                      command=_on_slide, showvalue=False)
        sl.set(int(p.value*100))
        sl.pack(fill=tk.X, padx=8)

        lo_e.bind("<Return>", lambda e: _update_range())
        hi_e.bind("<Return>", lambda e: _update_range())

    def _remove_slider(self, p: Param, row: tk.Frame):
        self.params.remove(p)
        row.destroy()
        # also destroy slider row (next widget after row in param_frame)
        self._redraw()

    # ═══════════════════════════════════════════
    #  COORDINATE TRANSFORMS
    # ═══════════════════════════════════════════
    def _math_to_canvas(self, mx, my):
        W = self.canvas.winfo_width()
        H = self.canvas.winfo_height()
        cx = W/2 + (mx - self.cx) * self.scale
        cy = H/2 - (my - self.cy) * self.scale
        return cx, cy

    def _canvas_to_math(self, cx, cy):
        W = self.canvas.winfo_width()
        H = self.canvas.winfo_height()
        mx = self.cx + (cx - W/2) / self.scale
        my = self.cy - (cy - H/2) / self.scale
        return mx, my

    # ═══════════════════════════════════════════
    #  DRAWING
    # ═══════════════════════════════════════════
    def _redraw(self):
        c = self.canvas
        W, H = c.winfo_width(), c.winfo_height()
        if W < 2 or H < 2:
            return
        c.delete("all")
        self._draw_grid(W, H)
        self._draw_axes(W, H)

        params = {p.name: p.value for p in self.params}

        for eq in self.equations:
            if not eq.visible or not eq.parsed:
                continue
            kind = eq.parsed[0]
            try:
                if kind == 'y':
                    _, expr = eq.parsed
                    self._draw_y_eq(eq, expr, params, W, H)
                elif kind == 'x':
                    _, expr = eq.parsed
                    self._draw_x_eq(eq, expr, params, W, H)
                elif kind == 'implicit':
                    _, lhs, rhs = eq.parsed
                    self._draw_implicit(eq, lhs, rhs, params, W, H)
                eq.error = False
                if eq.err_lbl: eq.err_lbl.config(text="")
            except Exception as ex:
                eq.error = True
                if eq.err_lbl: eq.err_lbl.config(text=f"⚠ {ex}")

        # Draw hover crosshair on top
        if hasattr(self, '_hover_cx') and self._hover_cx is not None:
            hx, hy = self._hover_cx, self._hover_cy
            c.create_line(hx, 0, hx, H, fill="#ffffff22", width=1, dash=(4,4))
            c.create_line(0, hy, W, hy, fill="#ffffff22", width=1, dash=(4,4))
            c.create_oval(hx-3, hy-3, hx+3, hy+3, fill="#ffffff55", outline="")

    def _nice_step(self, span_units):
        """Return a nice grid step for the given math span."""
        raw = span_units / 10
        mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
        for mult in [1, 2, 2.5, 5, 10]:
            step = mag * mult
            if span_units / step <= 12:
                return step
        return mag * 10

    def _draw_grid(self, W, H):
        c = self.canvas
        xl, yt = self._canvas_to_math(0, 0)
        xr, yb = self._canvas_to_math(W, H)

        step = self._nice_step(xr - xl)
        sub  = step / 5   # minor grid

        # minor grid
        x = math.floor(xl / sub) * sub
        while x <= xr:
            cx, _ = self._math_to_canvas(x, 0)
            c.create_line(cx, 0, cx, H, fill=GRID_MINOR, width=1)
            x += sub
        y = math.floor(yb / sub) * sub
        while y <= yt:
            _, cy = self._math_to_canvas(0, y)
            c.create_line(0, cy, W, cy, fill=GRID_MINOR, width=1)
            y += sub

        # major grid + tick labels
        x = math.floor(xl / step) * step
        while x <= xr:
            cx, _ = self._math_to_canvas(x, 0)
            c.create_line(cx, 0, cx, H, fill=GRID_MAJOR, width=1)
            if abs(x) > step * 0.01:
                _, ay = self._math_to_canvas(0, 0)
                ay = max(8, min(H-8, ay))
                lbl = f"{x:.4g}"
                c.create_text(cx, ay+12, text=lbl,
                              fill=LABEL_COL, font=("Segoe UI", 8), anchor="n")
            x += step

        y = math.floor(yb / step) * step
        while y <= yt:
            _, cy = self._math_to_canvas(0, y)
            c.create_line(0, cy, W, cy, fill=GRID_MAJOR, width=1)
            if abs(y) > step * 0.01:
                ax, _ = self._math_to_canvas(0, 0)
                ax = max(24, min(W-8, ax))
                lbl = f"{y:.4g}"
                c.create_text(ax-6, cy, text=lbl,
                              fill=LABEL_COL, font=("Segoe UI", 8), anchor="e")
            y += step

    def _draw_axes(self, W, H):
        c = self.canvas
        # x-axis
        _, ay = self._math_to_canvas(0, 0)
        ay = max(0, min(H, ay))
        c.create_line(0, ay, W, ay, fill=AXIS_COL, width=2)
        # y-axis
        ax, _ = self._math_to_canvas(0, 0)
        ax = max(0, min(W, ax))
        c.create_line(ax, 0, ax, H, fill=AXIS_COL, width=2)
        # origin label
        c.create_text(ax+3, ay+3, text="0",
                      fill=LABEL_COL, font=("Segoe UI", 8), anchor="nw")

    def _draw_y_eq(self, eq: EqRow, expr: str, params: dict, W: int, H: int):
        """Draw y = f(x) as a continuous smooth polyline, handling asymptotes."""
        c       = self.canvas
        xl, _   = self._canvas_to_math(0, 0)
        xr, _   = self._canvas_to_math(W, 0)
        _, yt   = self._canvas_to_math(0, 0)
        _, yb   = self._canvas_to_math(0, H)

        N    = W * 2          # sample every 0.5 canvas px for smoothness
        dx   = (xr - xl) / N
        YMAX = (yt - yb) * 6  # clip far off-screen

        segments = []
        seg      = []

        prev_y = None
        for i in range(N + 1):
            mx  = xl + i * dx
            my  = safe_eval(expr, mx, params)

            if my is None or not math.isfinite(my):
                if seg: segments.append(seg); seg = []
                prev_y = None
                continue

            if abs(my) > YMAX:
                if seg: segments.append(seg); seg = []
                prev_y = None
                continue

            # detect discontinuity / asymptote by checking large jumps
            if prev_y is not None and abs(my - prev_y) > YMAX * 0.5:
                if seg: segments.append(seg); seg = []

            cx, cy = self._math_to_canvas(mx, my)
            seg.append((cx, cy))
            prev_y = my

        if seg:
            segments.append(seg)

        for seg in segments:
            if len(seg) < 2:
                continue
            pts = [coord for pt in seg for coord in pt]
            c.create_line(*pts, fill=eq.color, width=2.5,
                          smooth=True, joinstyle=tk.ROUND, capstyle=tk.ROUND)

    def _draw_x_eq(self, eq: EqRow, expr: str, params: dict, W: int, H: int):
        """Draw x = f(y) — swap roles."""
        c      = self.canvas
        _, yt  = self._canvas_to_math(0, 0)
        _, yb  = self._canvas_to_math(0, H)
        xl, _  = self._canvas_to_math(0, 0)
        xr, _  = self._canvas_to_math(W, 0)

        N    = H * 2
        dy   = (yt - yb) / N
        XMAX = (xr - xl) * 6

        segments = []
        seg      = []
        prev_x   = None

        for i in range(N + 1):
            my = yb + i * dy
            mx = safe_eval(expr, my, params)

            if mx is None or not math.isfinite(mx):
                if seg: segments.append(seg); seg = []
                prev_x = None
                continue

            if abs(mx) > XMAX:
                if seg: segments.append(seg); seg = []
                prev_x = None
                continue

            if prev_x is not None and abs(mx - prev_x) > XMAX * 0.5:
                if seg: segments.append(seg); seg = []

            cx, cy = self._math_to_canvas(mx, my)
            seg.append((cx, cy))
            prev_x = mx

        if seg:
            segments.append(seg)

        for seg in segments:
            if len(seg) < 2:
                continue
            pts = [coord for pt in seg for coord in pt]
            c.create_line(*pts, fill=eq.color, width=2.5,
                          smooth=True, joinstyle=tk.ROUND, capstyle=tk.ROUND)

    def _draw_implicit(self, eq, lhs: str, rhs: str, params: dict, W: int, H: int):
        """
        Draw F(x,y) = G(x,y) by sign-change marching squares (fast pixel scan).
        For each grid cell, evaluate f = lhs-rhs at corners; if sign changes, the
        curve passes through → draw a small dot.
        """
        c = self.canvas
        xl, yt = self._canvas_to_math(0, 0)
        xr, yb = self._canvas_to_math(W, H)

        # Grid resolution: step 3 canvas pixels for speed
        STEP = 3
        pts = []

        prev_row = None
        cy_vals = range(0, H + STEP, STEP)

        for cy_i, cy in enumerate(cy_vals):
            my = self._canvas_to_math(0, cy)[1]
            cur_row = []
            for cx in range(0, W + STEP, STEP):
                mx = self._canvas_to_math(cx, 0)[0]
                lv = safe_eval_xy(lhs, mx, my, params)
                rv = safe_eval_xy(rhs, mx, my, params)
                if lv is None or rv is None or not math.isfinite(lv) or not math.isfinite(rv):
                    cur_row.append(None)
                else:
                    cur_row.append(lv - rv)
            # Check sign changes horizontally
            for j in range(len(cur_row) - 1):
                a, b = cur_row[j], cur_row[j+1]
                if a is not None and b is not None and a * b <= 0:
                    pts.append(j * STEP + STEP//2)
                    pts.append(cy)
            # Check sign changes vertically with prev_row
            if prev_row is not None:
                for j in range(min(len(cur_row), len(prev_row))):
                    a, b = prev_row[j], cur_row[j]
                    if a is not None and b is not None and a * b <= 0:
                        pts.append(j * STEP)
                        pts.append(cy - STEP//2)
            prev_row = cur_row

        # Draw all sign-change points as tiny squares
        for i in range(0, len(pts) - 1, 2):
            px, py = pts[i], pts[i+1]
            c.create_rectangle(px-1, py-1, px+2, py+2,
                                fill=eq.color, outline="")

    # ═══════════════════════════════════════════
    #  MOUSE / INTERACTION
    # ═══════════════════════════════════════════
    def _drag_start_cb(self, event):
        self._drag_start  = (event.x, event.y)
        self._drag_cx     = self.cx
        self._drag_cy     = self.cy
        self.canvas.config(cursor="fleur")
        self._hide_tooltip()

    def _drag_move_cb(self, event):
        if not self._drag_start:
            return
        dx = event.x - self._drag_start[0]
        dy = event.y - self._drag_start[1]
        self.cx = self._drag_cx - dx / self.scale
        self.cy = self._drag_cy + dy / self.scale
        self._redraw()

    def _drag_end_cb(self, event):
        self._drag_start = None
        self.canvas.config(cursor="crosshair")

    def _wheel_cb(self, event):
        factor = 1.12
        if event.num == 5 or (hasattr(event,'delta') and event.delta < 0):
            factor = 1 / factor
        mx, my = self._canvas_to_math(event.x, event.y)
        self.scale *= factor
        W = self.canvas.winfo_width()
        H = self.canvas.winfo_height()
        self.cx = mx - (event.x - W/2) / self.scale
        self.cy = my + (event.y - H/2) / self.scale
        self._redraw()

    def _motion_cb(self, event):
        mx, my = self._canvas_to_math(event.x, event.y)
        # Update coord bar
        self.coord_lbl.config(text=f"  x = {mx:.4f}   y = {my:.4f}  ")
        # Update crosshair state and redraw
        self._hover_cx = event.x
        self._hover_cy = event.y
        self._redraw()
        # Floating tooltip near cursor
        self._show_tooltip(event, mx, my)

    def _show_tooltip(self, event, mx, my):
        self._hide_tooltip()
        tw = tk.Toplevel(self.root)
        tw.wm_overrideredirect(True)
        sx = event.x_root + 16
        sy = event.y_root - 28
        tw.wm_geometry(f"+{sx}+{sy}")
        tk.Label(tw,
                 text=f"({mx:.3f}, {my:.3f})",
                 font=("Courier New", 9, "bold"),
                 bg="#1a1a2a", fg="#f9e2af",
                 padx=7, pady=3,
                 relief="flat",
                 highlightthickness=1,
                 highlightbackground="#45475a"
                 ).pack()
        self._tooltip_win = tw

    def _hide_tooltip(self):
        if self._tooltip_win:
            try: self._tooltip_win.destroy()
            except: pass
            self._tooltip_win = None

    def _canvas_leave(self, event):
        self._hover_cx = None
        self._hover_cy = None
        self._hide_tooltip()
        self._redraw()

    def _zoom_in(self):
        self.scale *= 1.25; self._redraw()

    def _zoom_out(self):
        self.scale /= 1.25; self._redraw()

    def _reset_view(self):
        self.cx = 0; self.cy = 0; self.scale = 60
        self._redraw()


# ═══════════════════════════════════════════════════════════════════
#  PRELOADED EXAMPLES  (shown on startup)
# ═══════════════════════════════════════════════════════════════════
STARTUP_EQUATIONS = [
    "sin(x)",
    "x^2 = y",
    "e^x / 5",
]

def main():
    root = tk.Tk()
    app  = GraphPlotter(root)

    # load example equations after window is ready
    def _load_examples():
        for i, expr in enumerate(STARTUP_EQUATIONS):
            if i == 0:
                # first row already exists
                eq = app.equations[0]
                eq.entry.insert(0, expr)
                eq.raw    = expr
                eq.parsed = parse_equation(expr)
            else:
                app._add_equation(text=expr)
        app._redraw()

    root.after(120, _load_examples)
    root.mainloop()

if __name__ == "__main__":
    main()
