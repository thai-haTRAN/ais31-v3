"""Graphical interface for the AIS 31 v3.0 part: T_irn and the online scheme.

    python ais31_gui.py [FILE]

Open a file, choose its format, and press Run (F5). The parameters of the
online scheme can be changed afterwards; "Recompute online" reruns only the
online part on the bits already loaded. All work happens in ais31_view.py.
"""
import os
import queue
import sys
import threading
import tkinter as tk
import traceback
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

HERE = os.path.dirname(os.path.abspath(sys.argv[0] if getattr(sys, "frozen", False) else __file__))
sys.path.insert(0, HERE)
import ais31_online as O  # noqa: E402
import ais31_view as V  # noqa: E402

REF_HEIGHT = 1440


def dpi_aware():
    """Declare DPI awareness on Windows before the window exists."""
    if sys.platform != "win32":
        return
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class App:
    def __init__(self, root, path=""):
        self.root = root
        self.res = self.bits = None
        self.q = queue.Queue()
        self.busy = False
        self._size()
        root.title("AIS 31 v3.0: T_irn and online tests")
        self._build()
        self._keys()
        self.file.set(path)
        self.status.set("Ready")

    # -- size from the real screen
    def _size(self):
        r = self.root
        h, w = r.winfo_screenheight(), r.winfo_screenwidth()
        dpi = r.winfo_fpixels("1i") or 96.0
        self.scale = min(1.15, max(0.78, h * 96.0 / dpi / REF_HEIGHT))
        r.tk.call("tk", "scaling", dpi / 72.0)
        ww, hh = min(1400, int(w * 0.94)), min(860, int(h * 0.90))
        r.geometry("%dx%d+%d+%d" % (ww, hh, (w - ww) // 2, max(0, (h - hh) // 3)))
        r.minsize(1000, 600)
        matplotlib.rcParams.update({"font.size": 10.0 * self.scale, "font.family": "DejaVu Sans"})
        ttk.Style(r).configure("Treeview", rowheight=tkfont.nametofont("TkDefaultFont").metrics("linespace") + 4)

    # -- layout: bottom blocks first
    def _build(self):
        ttk.Label(self.root, text="F5 run · F6 recompute online · Ctrl+S save report · F11 full screen",
                  anchor="w", foreground="#555").pack(side="bottom", fill="x", padx=6)
        bar = ttk.Frame(self.root)
        bar.pack(side="bottom", fill="x", padx=6)
        self.status = tk.StringVar()
        ttk.Label(bar, textvariable=self.status, anchor="w").pack(side="left", fill="x", expand=True)
        self.prog = ttk.Progressbar(bar, mode="indeterminate", length=160)
        self.prog.pack(side="right")
        pane = ttk.PanedWindow(self.root, orient="horizontal")
        pane.pack(fill="both", expand=True, padx=6, pady=6)
        left, inner = self._scroll_column(pane)
        right = ttk.Frame(pane)
        pane.add(left, weight=0)
        pane.add(right, weight=1)
        self._options(inner)
        self._results(right)

    def _scroll_column(self, parent):
        outer = ttk.Frame(parent)
        cv = tk.Canvas(outer, highlightthickness=0, width=tkfont.nametofont("TkDefaultFont").measure("0") * 44)
        sb = ttk.Scrollbar(outer, orient="vertical", command=cv.yview)
        inner = ttk.Frame(cv)
        inner.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        win = cv.create_window((0, 0), window=inner, anchor="nw")
        cv.bind("<Configure>", lambda e: cv.itemconfigure(win, width=e.width))
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both", expand=True)
        return outer, inner

    def _options(self, o):
        f = ttk.LabelFrame(o, text="Data file")
        f.pack(fill="x", pady=4)
        self.file = tk.StringVar()
        ttk.Entry(f, textvariable=self.file).pack(side="left", fill="x", expand=True, padx=2, pady=2)
        ttk.Button(f, text="Browse...", command=self._browse).pack(side="right", padx=2)

        f = ttk.LabelFrame(o, text="Format")
        f.pack(fill="x", pady=4)
        self.fmt = tk.StringVar(value="msb")
        for val, lab in (("msb", "Bytes, MSB first"), ("lsb", "Bytes, LSB first"),
                         ("w", "One W-bit sample per byte")):
            ttk.Radiobutton(f, text=lab, value=val, variable=self.fmt).pack(anchor="w")
        g = ttk.Frame(f)
        g.pack(anchor="w")
        ttk.Label(g, text="W").pack(side="left", padx=(18, 2))
        self.w = tk.StringVar(value="8")
        ttk.Spinbox(g, from_=1, to=8, textvariable=self.w, width=4).pack(side="left")

        f = ttk.LabelFrame(o, text="Online scheme (AIS 31 sec. 5.5.2)")
        f.pack(fill="x", pady=4)
        self.par = {}
        for i, (k, lab, typ) in enumerate(V.SCHEME_FIELDS):
            ttk.Label(f, text=k).grid(row=i, column=0, sticky="w", padx=2)
            v = tk.StringVar(value=str(O.SCENARIO_I[k]))
            ttk.Entry(f, textvariable=v, width=10).grid(row=i, column=1, sticky="we", padx=2)
            ttk.Label(f, text=lab, foreground="#555").grid(row=i, column=2, sticky="w", padx=2)
            self.par[k] = (v, typ)
        f.columnconfigure(2, weight=1)
        ttk.Label(f, text="m = 1024 bits per basic test").grid(row=len(V.SCHEME_FIELDS), column=0,
                                                               columnspan=3, sticky="w", padx=2)
        ttk.Button(f, text="Scenario I", command=self._reset).grid(row=len(V.SCHEME_FIELDS) + 1, column=0,
                                                                   columnspan=3, sticky="we", pady=2)
        self.exact = tk.BooleanVar(value=True)
        ttk.Checkbutton(f, text="Exact alarm probability (about 30 s)", variable=self.exact).grid(
            row=len(V.SCHEME_FIELDS) + 2, column=0, columnspan=3, sticky="w")

        f = ttk.Frame(o)
        f.pack(fill="x", pady=6)
        self.b_run = ttk.Button(f, text="Run", command=self.run)
        self.b_run.pack(side="left", expand=True, fill="x", padx=2)
        self.b_re = ttk.Button(f, text="Recompute online", command=self.recompute, state="disabled")
        self.b_re.pack(side="left", expand=True, fill="x", padx=2)
        f = ttk.Frame(o)
        f.pack(fill="x")
        ttk.Button(f, text="Save report", command=self.save_md).pack(side="left", expand=True, fill="x", padx=2)
        ttk.Button(f, text="Save plots", command=self.save_png).pack(side="left", expand=True, fill="x", padx=2)

    def _results(self, o):
        nb = ttk.Notebook(o)
        nb.pack(fill="both", expand=True)
        f = ttk.Frame(nb)
        cols = ("part", "item", "value", "rule", "verdict")
        self.table = ttk.Treeview(f, columns=cols, show="headings")
        for k, t in zip(cols, ("Part", "Item", "Value", "Rule / condition", "Verdict")):
            self.table.heading(k, text=t)
            self.table.column(k, width=int(110 * self.scale), anchor="w")
        self.table.tag_configure("bad", foreground="#b00020")
        self.table.pack(fill="both", expand=True)
        nb.add(f, text="Summary")
        f = ttk.Frame(nb)
        self.fig = Figure(figsize=(9.6, 4.4), dpi=96)
        self.canvas = FigureCanvasTkAgg(self.fig, master=f)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        V.ve(self.fig, None)
        nb.add(f, text="Plots")
        f = ttk.Frame(nb)
        self.text = tk.Text(f, wrap="none", font=("Courier", int(10 * self.scale)))
        self.text.pack(fill="both", expand=True)
        nb.add(f, text="Report")

    def _keys(self):
        r = self.root
        r.bind("<F5>", lambda e: self.run())
        r.bind("<F6>", lambda e: self.recompute())
        r.bind("<Control-s>", lambda e: self.save_md())
        r.bind("<F11>", lambda e: r.attributes("-fullscreen", not r.attributes("-fullscreen")))

    # -- options
    def _browse(self):
        p = filedialog.askopenfilename()
        if p:
            self.file.set(p)

    def _reset(self):
        for k, (v, _) in self.par.items():
            v.set(str(O.SCENARIO_I[k]))

    def scheme(self):
        S = {}
        for k, (v, typ) in self.par.items():
            try:
                S[k] = typ(v.get())
            except ValueError:
                raise ValueError("%s must be a number" % k)
        if S["N"] < 1 or S["k"] < 1 or not S["u"] < S["v"]:
            raise ValueError("need N >= 1, k >= 1 and u < v")
        return S

    # -- work in a thread, results back through the queue
    def _start(self, job, msg):
        if self.busy:
            return
        self.busy = True
        self.b_run.configure(state="disabled")
        self.b_re.configure(state="disabled")
        self.prog.start(12)
        self.status.set(msg)

        def work():
            try:
                self.q.put(("done", job()))
            except Exception:
                self.q.put(("error", traceback.format_exc()))
        threading.Thread(target=work, daemon=True).start()
        self.root.after(200, self._poll)

    def _poll(self):
        try:
            while True:
                kind, val = self.q.get_nowait()
                if kind == "log":
                    self.status.set(val)
                    continue
                self.busy = False
                self.prog.stop()
                self.b_run.configure(state="normal")
                self.b_re.configure(state="normal" if self.bits is not None else "disabled")
                if kind == "error":
                    self.status.set("Error")
                    messagebox.showerror("Error", val[-1500:])
                else:
                    self._show()
                return
        except queue.Empty:
            self.root.after(200, self._poll)

    def run(self):
        path = self.file.get().strip()
        if not os.path.isfile(path):
            messagebox.showwarning("Error", "Choose a data file first.")
            return
        try:
            S, w = self.scheme(), int(self.w.get())
        except ValueError as e:
            messagebox.showwarning("Error", str(e))
            return
        fmt, exact = self.fmt.get(), self.exact.get()

        def job():
            self.res, self.bits = V.run(path, fmt, w, S, exact, log=lambda s: self.q.put(("log", s)))
        self._start(job, "Running...")

    def recompute(self):
        if self.bits is None:
            return
        try:
            S = dict(O.SCENARIO_I, **self.scheme())
        except ValueError as e:
            messagebox.showwarning("Error", str(e))
            return
        exact = self.exact.get()

        def job():
            self.res["online"] = V.run_online(self.bits, S, exact, log=lambda s: self.q.put(("log", s)))
        self._start(job, "Recomputing the online scheme...")

    def _show(self):
        self.table.delete(*self.table.get_children())
        rows = V.summary(self.res)
        for r in rows:
            self.table.insert("", "end", values=r, tags=("bad",) if r[4] in ("Fail", "Alarm") else ())
        ft = tkfont.nametofont("TkDefaultFont")
        for j, k in enumerate(self.table["columns"]):
            wd = max([ft.measure(self.table.heading(k, "text"))] + [ft.measure(str(r[j])) for r in rows])
            self.table.column(k, width=wd + ft.measure("00"), stretch=False)
        V.ve(self.fig, self.res)
        self.canvas.draw_idle()
        self.text.delete("1.0", "end")
        self.text.insert("1.0", V.report_md(self.res))
        self.status.set("Finished in %.1f s, %d bits, P(1) = %.4f"
                        % (self.res["seconds"], self.res["meta"]["bits"], self.res["meta"]["p1"]))

    # -- saving
    def _save(self, ext, write):
        if self.res is None:
            return
        base = os.path.splitext(self.res["meta"]["file"])[0] + "_ais31" + ext
        p = filedialog.asksaveasfilename(defaultextension=ext, initialfile=base)
        if p:
            write(p)

    def save_md(self):
        self._save(".md", lambda p: open(p, "w", encoding="utf-8").write(V.report_md(self.res)))

    def save_png(self):
        self._save(".png", lambda p: self.fig.savefig(p, dpi=200))


def main():
    dpi_aware()
    root = tk.Tk()
    try:
        App(root, sys.argv[1] if len(sys.argv) > 1 else "")
        root.mainloop()
    except Exception:
        with open(os.path.join(HERE, "ais31_gui_error.log"), "a", encoding="utf-8") as f:
            f.write(traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
