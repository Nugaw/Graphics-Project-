"""
╔══════════════════════════════════════════════════════════════════╗
║        🎓 Algorithm Learner — Launcher Dashboard                 ║
║        Save this file in the SAME folder as code.py              ║
║        Run:  python launcher_dashboard.py                        ║
╚══════════════════════════════════════════════════════════════════╝
"""

import tkinter as tk
from tkinter import messagebox
import subprocess
import sys
import os
import math

# ─── COLOUR PALETTE ──────────────────────────────────────────────
BG_DARKEST = "#0d0d1a"
BG_DARK    = "#1e1e2e"
BG_MED     = "#2a2a3e"
BG_LIGHT   = "#363654"
ACCENT     = "#89b4fa"
GREEN      = "#a6e3a1"
RED        = "#f38ba8"
YELLOW     = "#f9e2af"
PURPLE     = "#cba6f7"
ORANGE     = "#fab387"
TEAL       = "#94e2d5"
PINK       = "#f5c2e7"
FG         = "#cdd6f4"
DIM        = "#585b70"

# ─── CARD DATA  (4 cards, Waves + Growth merged into Polynomials) ─
#  "mode" is passed as  --mode <value>  to code.py
CARDS = [
    {
        "emoji": "📐",
        "title": "Lines",
        "mode":  "lines",
        "items": [
            ("🔴", "DDA Line",       "Floating-point increments, rounding each step"),
            ("🟢", "Bresenham Line", "Integer-only decision parameter — no floats!"),
        ],
        "color": RED,
        "bg":    "#2e1f28",
        "desc":  "Two classic pixel-drawing algorithms. Learn why Bresenham avoids all floating-point math.",
    },
    {
        "emoji": "⭕",
        "title": "Conics",
        "mode":  "conics",
        "items": [
            ("🟣", "Circle",   "8-fold symmetry — 1 calc draws 8 pixels"),
            ("🟠", "Ellipse",  "Two-region midpoint approach"),
            ("🟤", "Parabola", "y = a(x-h)² + k vertex form"),
            ("🔴", "Hyperbola","Two symmetric branches"),
        ],
        "color": PURPLE,
        "bg":    "#28203a",
        "desc":  "Conic sections drawn pixel-by-pixel using midpoint decision parameters.",
    },
    {
        "emoji": "📊",
        "title": "Polynomials, Waves & Growth",
        "mode":  "graph_plotter",          # ← opens graph_plotter.py
        "items": [
            ("🟩", "Polynomial",   "ax² + bx + c  quadratic"),
            ("🌊", "Sine / Cosine","A·sin(f·x + φ)  waves"),
            ("🔵", "Exponential",  "e^x  fast growth"),
            ("🔷", "Logarithmic",  "ln(x)  slow growth"),
            ("📈", "Multi-plot",   "write any equation, sliders for params"),
        ],
        "color": GREEN,
        "bg":    "#1e2a20",
        "desc":  "Desmos-style graphing: type any equation, add sliders, plot multiple curves at once.",
    },
    {
        "emoji": "💜",
        "title": "Bezier Curve",
        "mode":  "bezier",
        "items": [
            ("💜", "Cubic Bezier", "4 control points, Bernstein basis functions"),
        ],
        "color": PINK,
        "bg":    "#2e1f2e",
        "desc":  "The math behind fonts, SVG paths, and animations — fully interactive.",
    },
]

MAIN_SCRIPT        = "code.py"          # ← main algorithm learner
GRAPH_PLOTTER_SCRIPT = "graph_plotter.py"  # ← Desmos-style plotter


# ─── ANIMATED RING BACKGROUND ────────────────────────────────────
class AnimatedBG:
    def __init__(self, canvas: tk.Canvas, w: int, h: int):
        self.canvas = canvas
        self.w, self.h = w, h
        self.t = 0
        self._draw()

    def _draw(self):
        self.canvas.delete("bg")
        cx, cy = self.w // 2, self.h // 2
        for i in range(7):
            r = 60 + i * 55 + 12 * math.sin(self.t + i * 0.9)
            self.canvas.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                outline="#89b4fa", width=1, tags="bg"
            )
        self.t += 0.025
        self.canvas.after(40, self._draw)


# ─── LAUNCHER DASHBOARD ──────────────────────────────────────────
class LauncherDashboard:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("🎓 Algorithm Learner — Launcher")
        root.geometry("1060x700")
        root.minsize(860, 560)
        root.configure(bg=BG_DARKEST)
        root.resizable(True, True)
        self._build_ui()

    # ── FULL UI ─────────────────────────────────
    def _build_ui(self):
        root = self.root

        # ── HERO ────────────────────────────────
        hero = tk.Frame(root, bg=BG_DARKEST, height=148)
        hero.pack(fill=tk.X)
        hero.pack_propagate(False)

        bg_canvas = tk.Canvas(hero, bg=BG_DARKEST, highlightthickness=0)
        bg_canvas.place(relx=0.5, rely=0.5, anchor="center", width=500, height=148)
        AnimatedBG(bg_canvas, 500, 148)

        tk.Label(hero, text="🎓",
                 font=("Segoe UI Emoji", 34),
                 bg=BG_DARKEST, fg=ACCENT).place(relx=0.5, y=14, anchor="n")
        tk.Label(hero,
                 text="Algorithm Learner  &  Graph Plotter",
                 font=("Georgia", 20, "bold"),
                 bg=BG_DARKEST, fg=FG).place(relx=0.5, y=60, anchor="n")
        tk.Label(hero,
                 text="Pick a category — each card opens only those algorithms",
                 font=("Segoe UI", 9),
                 bg=BG_DARKEST, fg=DIM).place(relx=0.5, y=100, anchor="n")

        # accent divider
        tk.Frame(root, bg=ACCENT, height=2).pack(fill=tk.X, padx=36, pady=(0, 0))

        # ── CARD GRID  (2 × 2) ──────────────────
        grid = tk.Frame(root, bg=BG_DARKEST)
        grid.pack(fill=tk.BOTH, expand=True, padx=24, pady=16)

        COLS = 2
        for idx, card in enumerate(CARDS):
            row, col = divmod(idx, COLS)
            grid.columnconfigure(col, weight=1)
            grid.rowconfigure(row, weight=1)
            self._make_card(grid, card, row, col)

        # ── BOTTOM BAR ──────────────────────────
        bar = tk.Frame(root, bg=BG_MED, height=44)
        bar.pack(fill=tk.X, side=tk.BOTTOM)
        bar.pack_propagate(False)

        tk.Label(bar, text="Or launch the full tool with every algorithm →",
                 font=("Segoe UI", 9), bg=BG_MED, fg=DIM
                 ).pack(side=tk.LEFT, padx=18, pady=12)

        tk.Button(
            bar,
            text="▶  Open ALL Algorithms",
            font=("Segoe UI", 9, "bold"),
            bg=ACCENT, fg="#1e1e2e",
            relief="flat", cursor="hand2",
            padx=18, pady=5,
            activebackground="#b8d4ff",
            command=lambda: self._launch("all")
        ).pack(side=tk.RIGHT, padx=18, pady=7)

        tk.Label(bar,
                 text="CG & DS Visual Learning Tool",
                 font=("Segoe UI", 8), bg=BG_MED, fg=DIM
                 ).pack(side=tk.RIGHT, padx=12, pady=12)

    # ── CARD BUILDER ────────────────────────────
    def _make_card(self, parent, card, row, col):
        # outer frame with coloured border on hover
        outer = tk.Frame(parent, bg=card["bg"],
                         highlightthickness=1,
                         highlightbackground=DIM)
        outer.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")

        # top colour stripe
        tk.Frame(outer, bg=card["color"], height=4).pack(fill=tk.X)

        inner = tk.Frame(outer, bg=card["bg"], padx=16, pady=10)
        inner.pack(fill=tk.BOTH, expand=True)

        # ── header ──────────────────────────────
        hrow = tk.Frame(inner, bg=card["bg"])
        hrow.pack(fill=tk.X)
        tk.Label(hrow, text=card["emoji"],
                 font=("Segoe UI Emoji", 20),
                 bg=card["bg"], fg=card["color"]).pack(side=tk.LEFT)
        tk.Label(hrow, text=card["title"],
                 font=("Georgia", 13, "bold"),
                 bg=card["bg"], fg=card["color"]).pack(side=tk.LEFT, padx=8)

        # ── description ─────────────────────────
        tk.Label(inner, text=card["desc"],
                 font=("Segoe UI", 8),
                 bg=card["bg"], fg=DIM,
                 wraplength=340, justify="left"
                 ).pack(anchor="w", pady=(3, 7))

        # ── algorithm list ───────────────────────
        for em, name, note in card["items"]:
            row_f = tk.Frame(inner, bg=BG_LIGHT, padx=8, pady=3)
            row_f.pack(fill=tk.X, pady=1)
            tk.Label(row_f, text=f"{em}  {name}",
                     font=("Segoe UI", 9, "bold"),
                     bg=BG_LIGHT, fg=FG).pack(side=tk.LEFT)
            tk.Label(row_f, text=f"  —  {note}",
                     font=("Segoe UI", 8),
                     bg=BG_LIGHT, fg=DIM).pack(side=tk.LEFT)

        # ── open button ──────────────────────────
        mode = card["mode"]
        btn = tk.Button(
            inner,
            text=f"Open  {card['emoji']}  {card['title']} →",
            font=("Segoe UI", 9, "bold"),
            bg=card["color"], fg="#1e1e2e",
            relief="flat", cursor="hand2",
            padx=12, pady=5,
            activebackground=card["color"],
            command=lambda m=mode: self._launch(m)
        )
        btn.pack(fill=tk.X, pady=(10, 2))

        # ── hover glow ───────────────────────────
        def _enter(e, o=outer, c=card["color"]):
            o.config(highlightbackground=c, highlightthickness=2)
        def _leave(e, o=outer):
            o.config(highlightbackground=DIM, highlightthickness=1)

        for w in self._all_children(outer):
            try:
                w.bind("<Enter>", _enter)
                w.bind("<Leave>", _leave)
            except Exception:
                pass
        outer.bind("<Enter>", _enter)
        outer.bind("<Leave>", _leave)

    def _all_children(self, widget):
        """Recursively yield widget and all its descendants."""
        yield widget
        for child in widget.winfo_children():
            yield from self._all_children(child)

    # ── LAUNCH ──────────────────────────────────
    def _launch(self, mode: str):
        script_dir = os.path.dirname(os.path.abspath(__file__))

        # Polynomials card opens the Desmos-style graph plotter
        if mode == "graph_plotter":
            target = os.path.join(script_dir, GRAPH_PLOTTER_SCRIPT)
            if not os.path.exists(target):
                messagebox.showerror(
                    "File Not Found",
                    f"Cannot find  '{GRAPH_PLOTTER_SCRIPT}'  in:\n{script_dir}\n\n"
                    "Make sure  graph_plotter.py  is in the same folder."
                )
                return
            try:
                subprocess.Popen([sys.executable, target], cwd=script_dir)
            except Exception as ex:
                messagebox.showerror("Launch Error", str(ex))
            return

        # All other cards open code.py with --mode flag
        main_path = os.path.join(script_dir, MAIN_SCRIPT)
        if not os.path.exists(main_path):
            messagebox.showerror(
                "File Not Found",
                f"Cannot find  '{MAIN_SCRIPT}'  in:\n{script_dir}\n\n"
                "Make sure both files are in the same folder and your "
                f"main script is named  '{MAIN_SCRIPT}'."
            )
            return
        try:
            proc = subprocess.Popen(
                [sys.executable, main_path, "--mode", mode],
                cwd=script_dir,
                stderr=subprocess.PIPE,
                stdout=subprocess.PIPE,
            )
            # Give it 1.5 s to start; if it dies immediately, show the error
            import threading
            def _watch(p):
                try:
                    p.wait(timeout=1.5)
                    # process already ended — it crashed
                    err = (p.stderr.read() or b"").decode(errors="replace").strip()
                    if err:
                        messagebox.showerror(
                            "Launch Error",
                            f"'{MAIN_SCRIPT}' crashed on startup:\n\n{err[-800:]}"
                        )
                except subprocess.TimeoutExpired:
                    pass  # still running — good
            threading.Thread(target=_watch, args=(proc,), daemon=True).start()
        except Exception as ex:
            messagebox.showerror("Launch Error", str(ex))


# ─── ENTRY POINT ─────────────────────────────────────────────────
def main():
    root = tk.Tk()
    LauncherDashboard(root)
    root.mainloop()

if __name__ == "__main__":
    main()
