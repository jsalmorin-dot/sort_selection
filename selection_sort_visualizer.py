"""
Selection Sort - Step-by-Step Tkinter Visualizer (HUMAN edition)
================================================================
Each element is now a PERSON (name, height, weight, age) drawn as a little
human figure. Pick what to sort by: Height, Weight or Age.

How code and visuals stay synchronized
--------------------------------------
The REAL `selection_sort()` function below is executed once under
`sys.settrace()`. Every time Python is about to run a line of that function,
the tracer records (line number, copy of the list, values of i / j / min_idx).
The GUI then replays these recorded events one by one, so:
    highlighted code line  ==  line Python really executed
    human figures          ==  variable values at that moment
    explanation text       ==  generated from those same values

How people are sorted without changing the algorithm
----------------------------------------------------
`Person` is a float subclass whose numeric value is the chosen attribute
(height / weight / age). So `arr[j] < arr[min_idx]` compares the chosen
attribute, while each Person still carries its own name and other data.

Figure drawing
--------------
 - figure SIZE        -> proportional to the value being sorted
 - body WIDTH         -> from the person's BMI (heavier = wider)
 - big head           -> children (age < 13)
 - grey hair          -> age >= 60
 - body colour        -> algorithm state (sorted / i / j / min_idx)

Run:  python selection_sort_people_visualizer.py        (Tkinter only)
CSV format (optional):  name,height_cm,weight_kg,age   (header row is skipped)
"""
import csv
import inspect
import os
import random
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

MAX_ITEMS = 20  # keeps the figures readable on a classroom projector
UNITS = {"height": "cm", "weight": "kg", "age": "years"}


# ----------------------------------------------------------------------------
# 1. THE ALGORITHM (this exact source is shown in the code panel)
# ----------------------------------------------------------------------------
def selection_sort(arr):
    n = len(arr)
    # Outer loop: i is the position we are about to fill
    for i in range(n - 1):
        # Assume the first unsorted element is the smallest
        min_idx = i
        # Inner loop: scan the rest of the unsorted part
        for j in range(i + 1, n):
            if arr[j] < arr[min_idx]:
                min_idx = j
        # Put the smallest value found into position i
        if min_idx != i:
            arr[i], arr[min_idx] = arr[min_idx], arr[i]
    return arr


SOURCE_LINES = inspect.getsource(selection_sort).splitlines()


class Person(float):
    """A float (the attribute being sorted) that also remembers who it is."""

    def __new__(cls, name, height, weight, age, key):
        obj = super().__new__(cls, {"height": height, "weight": weight, "age": age}[key])
        obj.name, obj.height, obj.weight, obj.age = name, height, weight, age
        return obj


def classify(line):
    """Give each source line a 'role' so explanations can be generated."""
    s = line.split("#")[0].strip()
    table = [
        ("n = len(arr)", "init_n"),
        ("for i in range", "for_i"),
        ("min_idx = i", "init_min"),
        ("for j in range", "for_j"),
        ("if arr[j] < arr[min_idx]", "cmp"),
        ("min_idx = j", "newmin"),
        ("if min_idx != i", "swapcheck"),
        ("arr[i], arr[min_idx]", "swap"),
        ("return arr", "ret"),
    ]
    for prefix, role in table:
        if s.startswith(prefix):
            return role
    return None  # def line, comments, blanks


ROLES = [classify(l) for l in SOURCE_LINES]


# ----------------------------------------------------------------------------
# 2. TRACING: run the real function and record every executed line
# ----------------------------------------------------------------------------
def record_trace(data):
    code = selection_sort.__code__
    events = []

    def local_tracer(frame, event, arg):
        if event == "line":
            loc = frame.f_locals
            events.append({
                "line": frame.f_lineno - code.co_firstlineno,  # 0-based
                "arr": list(loc["arr"]),
                "i": loc.get("i"),
                "j": loc.get("j"),
                "m": loc.get("min_idx"),
            })
        return local_tracer

    def global_tracer(frame, event, arg):
        return local_tracer if frame.f_code is code else None

    work = list(data)
    old = sys.gettrace()
    sys.settrace(global_tracer)
    try:
        result = selection_sort(work)
    finally:
        sys.settrace(old)
    return events, result


def fmt(v):
    return str(int(v)) if float(v).is_integer() else f"{v:g}"


def build_steps(data, key="height"):
    """Turn raw trace events into display steps (state + explanation + counters)."""
    events, result = record_trace(data)
    n = len(data)
    comps = swaps = 0
    steps = []

    def who(p):  # "Ann (165 cm)"
        return f"{p.name} ({fmt(p)} {UNITS[key]})"

    for k, e in enumerate(events):
        role = ROLES[e["line"]]
        nxt = events[k + 1] if k + 1 < len(events) else None
        nrole = ROLES[nxt["line"]] if nxt else None
        arr, i, j, m = e["arr"], e["i"], e["j"], e["m"]
        sorted_cnt = 0
        text = ""

        if role == "init_n":
            i = j = m = None
            text = f"Store the number of people: n = {n}. We sort by {key}."
        elif role == "for_i":
            j = m = None
            if nrole == "init_min":
                i = nxt["i"]
                sorted_cnt = i
                text = (f"Outer loop, pass {i + 1} of {n - 1}: find the person with the "
                        f"lowest {key} in positions {i}..{n - 1} and place them at index {i}.")
            else:
                i = None
                sorted_cnt = n
                text = "Outer loop finished: every person is now in their final position."
        elif role == "init_min":
            j = None
            sorted_cnt = i
            text = (f"Assume the first unsorted person, {who(arr[i])}, has the lowest "
                    f"{key} so far: min_idx = {i}.")
        elif role == "for_j":
            sorted_cnt = i
            if nrole == "cmp":
                j = nxt["j"]
                text = f"Inner loop: next candidate is j = {j}, {who(arr[j])}."
            else:
                j = None
                text = (f"Inner loop finished. The lowest {key} in the unsorted part "
                        f"belongs to {who(arr[m])}.")
        elif role == "cmp":
            comps += 1
            sorted_cnt = i
            a, b = arr[j], arr[m]
            text = (f"Comparison #{comps}: is {arr[j].name} ({fmt(a)}) less than the current "
                    f"minimum {arr[m].name} ({fmt(b)})?  "
                    f"{'YES' if a < b else 'NO, keep current minimum'}.")
        elif role == "newmin":
            sorted_cnt = i
            text = (f"{fmt(arr[j])} < {fmt(arr[m])}, so a new minimum is found: "
                    f"{arr[j].name}. min_idx = {j}.")
            m = j  # show the state AFTER the assignment
        elif role == "swapcheck":
            j = None
            sorted_cnt = i
            if m != i:
                text = (f"min_idx ({m}) != i ({i}): {arr[m].name} is not yet in place, "
                        f"so they must be swapped into position {i}.")
            else:
                text = (f"min_idx == i ({i}): {arr[i].name} ({fmt(arr[i])}) already has the "
                        f"lowest {key} of the unsorted part, so NO swap is needed.")
        elif role == "swap":
            j = None
            swaps += 1
            a, b = arr[i], arr[m]
            arr = nxt["arr"]  # show the list AFTER the swap
            sorted_cnt = i + 1
            text = (f"Swap #{swaps}: {a.name} ({fmt(a)}) <-> {b.name} ({fmt(b)}). "
                    f"{b.name} is now in final position {i}.")
        elif role == "ret":
            i = j = m = None
            sorted_cnt = n
            text = "Return the sorted list."

        steps.append({"line": e["line"], "arr": list(arr), "i": i, "j": j, "m": m,
                      "sorted": sorted_cnt, "text": text, "comps": comps, "swaps": swaps})

    order = ", ".join(f"{p.name} ({fmt(p)})" for p in result)
    steps.append({"line": steps[-1]["line"], "arr": list(result), "i": None, "j": None,
                  "m": None, "sorted": n, "comps": comps, "swaps": swaps,
                  "text": (f"DONE! Sorted by {key}: {order}\n"
                           f"Total comparisons = {comps} (always n(n-1)/2 = {n * (n - 1) // 2}), "
                           f"total swaps = {swaps}.")})
    return steps, result


# ----------------------------------------------------------------------------
# 3. INPUT HELPERS
# ----------------------------------------------------------------------------
DEFAULT_PEOPLE = [("Ann", 165, 58, 24), ("Ben", 182, 85, 35), ("Cara", 110, 20, 6),
                  ("Dan", 175, 70, 68), ("Eli", 150, 45, 12), ("Fay", 158, 62, 45)]
NAME_POOL = ["Ann", "Ben", "Cara", "Dan", "Eli", "Fay", "Gus", "Hana", "Ivan", "Jo",
             "Kim", "Leo", "Mia", "Noah", "Olga", "Pat", "Quin", "Rosa", "Sam", "Tina"]


def to_number(token):
    f = float(token)
    return int(f) if f.is_integer() else f


def parse_people(text):
    """'Ann 165 58 24; Ben 182 85 35'  ->  [(name, height, weight, age), ...]"""
    people = []
    for chunk in text.split(";"):
        t = chunk.replace(",", " ").split()
        if not t:
            continue
        if len(t) < 4:
            raise ValueError
        h, w, a = (to_number(x) for x in t[-3:])
        people.append((" ".join(t[:-3]), h, w, a))
    return people


def load_csv(path):
    """Read rows of: name,height,weight,age (rows that are not numeric are skipped)."""
    people = []
    with open(path, newline="") as fh:
        for row in csv.reader(fh):
            if len(row) < 4:
                continue
            try:
                h, w, a = (to_number(c.strip()) for c in row[1:4])
            except ValueError:
                continue  # header row
            people.append((row[0].strip(), h, w, a))
    return people


def random_people(count=8):
    people = []
    for name in random.sample(NAME_POOL, count):
        age = random.randint(4, 80)
        height = round(75 + min(age, 18) * 5.8 + random.randint(-12, 12))
        weight = max(15, round(height - 100 + random.randint(-12, 22)))
        people.append((name, height, weight, age))
    return people


# ----------------------------------------------------------------------------
# 4. THE GUI
# ----------------------------------------------------------------------------
COL = {"default": "#7fb2e5", "sorted": "#8fce8f", "i": "#a58ad6",
       "j": "#f5a742", "min": "#e45b5b", "bg": "#fafafa", "skin": "#ffe0bd"}


class App:
    def __init__(self, root):
        self.root = root
        root.title("Selection Sort Visualizer - People")
        root.geometry("1180x700")
        root.minsize(860, 540)

        self.people = list(DEFAULT_PEOPLE)
        self.key = tk.StringVar(value="height")
        self.data, self.steps, self.idx = [], [], -1
        self.running = False
        self.after_id = None

        self._build_ui()
        self.load_people(self.people)

    # ---------- layout ----------
    def _build_ui(self):
        root = self.root
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        top = ttk.Frame(root, padding=(8, 6))
        top.grid(row=0, column=0, sticky="ew")
        row1 = ttk.Frame(top)
        row1.pack(fill="x")
        ttk.Label(row1, text="People:").pack(side="left")
        self.entry = ttk.Entry(row1, width=60)
        self.entry.pack(side="left", padx=4)
        self.entry.bind("<Return>", lambda e: self.apply_entry())
        ttk.Button(row1, text="Apply", command=self.apply_entry).pack(side="left")
        ttk.Button(row1, text="Load CSV...", command=self.pick_csv).pack(side="left", padx=4)
        ttk.Button(row1, text="Random", command=self.random_data).pack(side="left")
        self.src_label = ttk.Label(row1, text="", foreground="#555")
        self.src_label.pack(side="left", padx=10)

        row2 = ttk.Frame(top)
        row2.pack(fill="x", pady=(6, 0))
        ttk.Label(row2, text="Sort by:", font=("Segoe UI", 10, "bold")).pack(side="left")
        for key, label in (("height", "Height (cm)"), ("weight", "Weight (kg)"),
                           ("age", "Age (years)")):
            ttk.Radiobutton(row2, text=label, value=key, variable=self.key,
                            command=self.rebuild).pack(side="left", padx=8)
        ttk.Label(row2, text="format:  name height weight age ;  name height weight age ...",
                  foreground="#888").pack(side="left", padx=16)

        pane = ttk.PanedWindow(root, orient="horizontal")
        pane.grid(row=1, column=0, sticky="nsew", padx=8)

        left = ttk.LabelFrame(pane, text="Python code (executing line highlighted)")
        self.code = tk.Text(left, width=46, font=("Courier New", 11), wrap="none",
                            state="normal", bg="#1e1e2e", fg="#e6e6e6", cursor="arrow")
        for n, line in enumerate(SOURCE_LINES, 1):
            self.code.insert("end", f"{n:>2}  {line}\n")
        self.code.tag_configure("hl", background="#ffe066", foreground="#000000")
        self.code.tag_configure("cm", foreground="#8a8fa3")
        for n, line in enumerate(SOURCE_LINES, 1):
            if line.strip().startswith("#"):
                self.code.tag_add("cm", f"{n}.0", f"{n}.end")
        self.code.configure(state="disabled")
        self.code.pack(fill="both", expand=True, padx=4, pady=4)
        pane.add(left, weight=1)

        right = ttk.Frame(pane)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(right, bg=COL["bg"], highlightthickness=1,
                                highlightbackground="#bbb", height=300)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda e: self.draw())

        info = ttk.LabelFrame(right, text="Execution explanation")
        info.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.expl = tk.Label(info, text="", justify="left", anchor="nw", height=4,
                             font=("Segoe UI", 11), wraplength=600)
        self.expl.pack(fill="x", padx=6, pady=4)
        info.bind("<Configure>", lambda e: self.expl.config(wraplength=max(200, e.width - 20)))

        stats = ttk.LabelFrame(right, text="Execution tracking")
        stats.grid(row=2, column=0, sticky="ew", pady=(6, 0))
        self.stats = ttk.Label(stats, font=("Courier New", 10), justify="left")
        self.stats.pack(anchor="w", padx=6, pady=4)
        pane.add(right, weight=3)

        bar = ttk.Frame(root, padding=8)
        bar.grid(row=2, column=0, sticky="ew")
        self.btn_run = ttk.Button(bar, text="Start", width=9, command=self.toggle_run)
        self.btn_run.pack(side="left")
        ttk.Button(bar, text="Prev Step", command=self.prev_step).pack(side="left", padx=4)
        ttk.Button(bar, text="Next Step", command=self.next_step).pack(side="left")
        ttk.Button(bar, text="Reset", command=self.reset).pack(side="left", padx=4)
        ttk.Label(bar, text="   Speed:").pack(side="left")
        self.speed = tk.IntVar(value=5)
        ttk.Scale(bar, from_=1, to=10, variable=self.speed, length=160).pack(side="left", padx=4)
        ttk.Label(bar, text="(slow -> fast)", foreground="#666").pack(side="left")

    # ---------- data ----------
    def load_people(self, people, source="default sample"):
        if not people:
            messagebox.showerror("No data", "Please provide at least one person.")
            return
        if len(people) > MAX_ITEMS:
            messagebox.showwarning("Too many people",
                                   f"Only the first {MAX_ITEMS} people are used for readability.")
            people = people[:MAX_ITEMS]
        self.people = list(people)
        self.entry.delete(0, "end")
        self.entry.insert(0, "; ".join(f"{n} {fmt(h)} {fmt(w)} {fmt(a)}"
                                       for n, h, w, a in self.people))
        self.src_label.config(text=f"Source: {source}")
        self.rebuild()

    def rebuild(self):
        """Re-run the traced algorithm for the currently selected attribute."""
        self.stop()
        self.btn_run.config(text="Start")
        key = self.key.get()
        self.data = [Person(n, h, w, a, key) for n, h, w, a in self.people]
        self.steps, _ = build_steps(self.data, key)
        self.idx = -1
        self.show()

    def apply_entry(self):
        try:
            self.load_people(parse_people(self.entry.get()), "manual input")
        except ValueError:
            messagebox.showerror("Invalid input",
                                 "Use:  name height weight age ; name height weight age ...")

    def pick_csv(self):
        folder = os.path.dirname(os.path.abspath(__file__))
        path = filedialog.askopenfilename(initialdir=folder, title="Choose CSV dataset",
                                          filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if path:
            try:
                self.load_people(load_csv(path), os.path.basename(path))
            except OSError as exc:
                messagebox.showerror("Cannot open file", str(exc))

    def random_data(self):
        self.load_people(random_people(), "random")

    # ---------- execution control ----------
    def toggle_run(self):
        if self.running:  # Pause
            self.stop()
            self.btn_run.config(text="Resume")
            return
        if self.idx >= len(self.steps) - 1:  # finished -> start over
            self.idx = -1
        self.running = True
        self.btn_run.config(text="Pause")
        self.tick()

    def tick(self):
        if not self.running:
            return
        if self.idx >= len(self.steps) - 1:
            self.stop()
            self.btn_run.config(text="Start")
            return
        self.idx += 1
        self.show()
        self.after_id = self.root.after(1100 - int(self.speed.get()) * 100, self.tick)

    def stop(self):
        self.running = False
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def next_step(self):
        self.stop()
        self.btn_run.config(text="Resume" if self.idx >= 0 else "Start")
        if self.idx < len(self.steps) - 1:
            self.idx += 1
            self.show()

    def prev_step(self):
        self.stop()
        self.btn_run.config(text="Resume" if self.idx > 0 else "Start")
        if self.idx >= 0:
            self.idx -= 1
            self.show()

    def reset(self):
        self.stop()
        self.idx = -1
        self.btn_run.config(text="Start")
        self.show()

    # ---------- rendering ----------
    def show(self):
        s = self.steps[self.idx] if self.idx >= 0 else None
        self.code.configure(state="normal")
        self.code.tag_remove("hl", "1.0", "end")
        if s:
            ln = s["line"] + 1
            self.code.tag_add("hl", f"{ln}.0", f"{ln}.end")
            self.code.see(f"{ln}.0")
        self.code.configure(state="disabled")

        self.expl.config(text=s["text"] if s else
                         "Ready. Press Start to run, or Next Step to go one operation at a time.")
        key = self.key.get()
        total = len(self.steps)
        arr = s["arr"] if s else self.data
        self.stats.config(text=(
            f"Sorting by: {key} ({UNITS[key]})\n"
            f"Step: {self.idx + 1}/{total}    Comparisons: {s['comps'] if s else 0}    "
            f"Swaps: {s['swaps'] if s else 0}\n"
            f"i = {self._v(s, 'i')}   j = {self._v(s, 'j')}   min_idx = {self._v(s, 'm')}\n"
            f"arr = [{', '.join(fmt(v) for v in arr)}]"
            + ("\nSTATUS: FINISHED - everyone is sorted" if self.idx == total - 1 else "")))
        self.draw()

    @staticmethod
    def _v(s, key):
        return "-" if not s or s[key] is None else s[key]

    def draw_person(self, c, cx, by, H, bw, p, color, hi):
        """Draw one human figure standing on y=by with total height H."""
        kid = p.age < 13
        bmi = p.weight / ((p.height / 100.0) ** 2) if p.height else 22
        ratio = min(0.46, max(0.16, 0.16 + (bmi - 15) * 0.012))
        tw = max(6, min(H * ratio, bw * 0.85))             # torso width
        head_d = min(H * (0.28 if kid else 0.20), bw * 0.9)
        torso_len = H * (0.30 if kid else 0.33)
        y0 = by - H                                         # top of head
        ttop = y0 + head_d + 1
        tbot = ttop + torso_len
        lw = max(2, tw * 0.26)

        # legs
        for sx in (-1, 1):
            c.create_line(cx + sx * tw * 0.22, tbot - 2, cx + sx * tw * 0.26, by,
                          fill=color, width=lw, capstyle="round")
        # arms
        for sx in (-1, 1):
            c.create_line(cx + sx * tw * 0.5, ttop + 3,
                          cx + sx * (tw * 0.5 + H * 0.05), ttop + torso_len * 0.85,
                          fill=color, width=max(2, tw * 0.2), capstyle="round")
        # torso
        c.create_polygon(cx - tw / 2, ttop, cx + tw / 2, ttop,
                         cx + tw * 0.42, tbot, cx - tw * 0.42, tbot,
                         fill=color, outline="#444", smooth=False)
        # head
        c.create_oval(cx - head_d / 2, y0, cx + head_d / 2, y0 + head_d,
                      fill=COL["skin"], outline="#444")
        hair = "#cfcfcf" if p.age >= 60 else "#5a3b25"
        c.create_arc(cx - head_d / 2, y0, cx + head_d / 2, y0 + head_d,
                     start=10, extent=160, fill=hair, outline=hair)
        if head_d >= 12:                                    # face
            ey = y0 + head_d * 0.55
            for sx in (-1, 1):
                c.create_oval(cx + sx * head_d * 0.2 - 1.5, ey - 1.5,
                              cx + sx * head_d * 0.2 + 1.5, ey + 1.5, fill="#222", outline="")
            c.create_arc(cx - head_d * 0.22, y0 + head_d * 0.5, cx + head_d * 0.22,
                         y0 + head_d * 0.85, start=200, extent=140, style="arc", outline="#222")

    def draw(self):
        c = self.canvas
        c.delete("all")
        w, h = max(c.winfo_width(), 200), max(c.winfo_height(), 160)
        s = self.steps[self.idx] if self.idx >= 0 else None
        arr = s["arr"] if s else self.data
        if not arr:
            return
        key = self.key.get()
        n = len(arr)
        left, right, top, bottom = 12, 12, 70, 62
        bw = (w - left - right) / n
        hi = max(max(float(p) for p in arr), 1e-9)
        usable = h - top - bottom
        base_y = h - bottom
        fsize = 11 if bw >= 40 else 9 if bw >= 28 else 7
        show_name = bw >= 34

        # legend
        x = 10
        for name, color in (("unsorted", COL["default"]), ("sorted", COL["sorted"]),
                            ("i (slot to fill)", COL["i"]), ("j (comparing)", COL["j"]),
                            ("min_idx", COL["min"])):
            c.create_rectangle(x, 10, x + 12, 22, fill=color, outline="")
            c.create_text(x + 16, 16, text=name, anchor="w", font=("Segoe UI", 9))
            x += 24 + 7 * len(name)
        c.create_text(10, 40, anchor="w", font=("Segoe UI", 11, "bold"), fill="#333",
                      text=f"Sorting by {key} ({UNITS[key]}): figure size = {key}; "
                           f"body width = BMI; big head = child; grey hair = 60+")

        c.create_line(left, base_y, w - right, base_y, fill="#999")  # ground

        for k, p in enumerate(arr):
            cx = left + (k + 0.5) * bw
            H = max(34.0, float(p) / hi * usable)
            color = COL["default"]
            tags = []
            if s and k < s["sorted"]:
                color = COL["sorted"]
            if s and k == s["i"]:
                color, tags = COL["i"], tags + ["i"]
            if s and k == s["m"]:
                color, tags = COL["min"], tags + ["min"]
            if s and k == s["j"]:
                color, tags = COL["j"], tags + ["j"]

            self.draw_person(c, cx, base_y, H, bw, p, color, hi)
            c.create_text(cx, base_y - H - 9, text=fmt(p), font=("Segoe UI", fsize, "bold"))
            c.create_text(cx, base_y + 10, text=str(k), fill="#666", font=("Segoe UI", fsize))
            row = 24
            if show_name:
                name = p.name if bw >= 60 else p.name[:5]
                c.create_text(cx, base_y + row, text=name, font=("Segoe UI", fsize))
                row += 14
            if tags:
                c.create_text(cx, base_y + row, text=",".join(tags), fill="#222",
                              font=("Segoe UI", fsize, "bold"))


if __name__ == "__main__":
    tk_root = tk.Tk()
    App(tk_root)
    tk_root.mainloop()
