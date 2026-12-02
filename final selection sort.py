"""
Selection Sort - Step-by-Step Tkinter Visualizer  (PEOPLE edition)
===================================================================
Every element is a PERSON (name, height, weight, age) drawn as a human figure.
Choose what to sort by with the  Height | Weight | Age  switch.

Each mode looks different on purpose
------------------------------------
  Height : figure height = height, dashed cm ruler in the background
  Weight : everyone is the same height, body WIDTH = weight, on a bathroom scale
  Age    : life stages - baby, child, teen (cap), adult, senior (cane, grey hair)
  Shirt colour always shows what the algorithm is doing (sorted / i / j / min_idx).

How code and visuals stay synchronized
--------------------------------------
The REAL `selection_sort()` function below is executed once under
`sys.settrace()`. Every time Python is about to run a line of that function,
the tracer records (line number, copy of the list, values of i / j / min_idx).
The GUI then replays these recorded events one by one, so:
    highlighted code line  ==  line Python really executed
    people / pointers      ==  variable values at that moment
    explanation text       ==  generated from those same values

How people are sorted without touching the algorithm
----------------------------------------------------
`Person` is a float subclass whose numeric value is the chosen attribute, so
`arr[j] < arr[min_idx]` compares height / weight / age, while each Person still
carries its own name and other data.

Run:  python selection_sort_people_visualizer.py      (Tkinter only, no installs)
Keys: Right = next step, Left = previous step, Space = start / pause
CSV (optional) columns:  name,height_cm,weight_kg,age   (header row is skipped)
"""
import csv
import inspect
import os
import random
import re
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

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
            text = f"Store the number of people: n = {n}. We will sort them by {key}."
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

        steps.append({"line": e["line"], "role": role, "arr": list(arr), "i": i, "j": j,
                      "m": m, "sorted": sorted_cnt, "text": text,
                      "comps": comps, "swaps": swaps})

    order = ", ".join(f"{p.name} ({fmt(p)})" for p in result)
    steps.append({"line": steps[-1]["line"], "role": "done", "arr": list(result), "i": None,
                  "j": None, "m": None, "sorted": n, "comps": comps, "swaps": swaps,
                  "text": (f"DONE! Sorted by {key}: {order}\n"
                           f"Total comparisons = {comps} (always n(n-1)/2 = {n * (n - 1) // 2}), "
                           f"total swaps = {swaps}.")})
    return steps, result


# ----------------------------------------------------------------------------
# 3. INPUT HELPERS
# ----------------------------------------------------------------------------
DEFAULT_PEOPLE = [("Ann", 165, 58, 24), ("Ben", 182, 95, 35), ("Cara", 110, 20, 6),
                  ("Dan", 175, 72, 68), ("Eli", 150, 45, 14), ("Fay", 158, 62, 45),
                  ("Gus", 70, 9, 1)]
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
    ages = random.sample(range(1, 82), count)
    for name, age in zip(random.sample(NAME_POOL, count), ages):
        height = round(70 + min(age, 18) * 6.0 + random.randint(-8, 12))
        if age > 12:
            weight = (height - 100) + random.randint(-10, 30)
        else:
            weight = height * 0.22 + random.randint(-2, 5)
        people.append((name, height, max(8, round(weight)), age))
    return people


# ----------------------------------------------------------------------------
# 4. DRAWING (module-level so it is easy to test; uses only canvas calls)
# ----------------------------------------------------------------------------
STATE = {"default": "#6fa8e8", "sorted": "#6fcf8a", "i": "#a58ad6",
         "j": "#f5a742", "min": "#e45b5b"}
THEMES = {  # sky top, sky bottom, floor, shadow
    "height": ("#d9e6ff", "#f6f9ff", "#dfe7f5", "#c3cee3"),
    "weight": ("#ffe3c4", "#fff9f1", "#f6e8d6", "#e3cfb6"),
    "age": ("#e4dcff", "#f9f7ff", "#e9e4f7", "#d1c9e8"),
}
TITLES = {
    "height": ("Sorting by HEIGHT", "Taller person = bigger value. The dashed lines are a ruler in cm."),
    "weight": ("Sorting by WEIGHT", "Everyone has the same height - a wider body means heavier. They stand on a scale."),
    "age": ("Sorting by AGE", "Life stages: baby, child, teen (cap), adult, senior (grey hair, glasses, cane)."),
}
SKINS = ["#ffdcb8", "#f1c27d", "#d9a066", "#a9714b"]
HAIRS = ["#3b2a1d", "#1f1a17", "#8a5a2b", "#c9a14a", "#5a3b25"]
PANTS = ["#3b4a6b", "#4a4a52", "#5b4636"]
FONTS = {"ui": "Arial", "mono": "Courier New"}


def font(size, bold=False, italic=False):
    style = " ".join(x for x in ("bold" if bold else "", "italic" if italic else "") if x)
    return (FONTS["ui"], size, style) if style else (FONTS["ui"], size)


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    ra, rb = _rgb(a), _rgb(b)
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(ra, rb))


def shade(color, f):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(x * f))) for x in _rgb(color))


def vgradient(c, x0, y0, x1, y1, top, bot, steps=28):
    for k in range(steps):
        ya = y0 + (y1 - y0) * k / steps
        yb = y0 + (y1 - y0) * (k + 1) / steps + 1
        c.create_rectangle(x0, ya, x1, yb, fill=mix(top, bot, k / (steps - 1)), outline="")


def pill(c, cx, cy, text, fill, fg, fnt, outline=""):
    """A rounded label."""
    size = fnt[1]
    w = max(18, len(text) * size * 0.66 + 12)
    r = size * 0.9
    c.create_rectangle(cx - w / 2 + r, cy - r, cx + w / 2 - r, cy + r, fill=fill, outline="")
    for sx in (-1, 1):
        ex = cx + sx * (w / 2 - r)
        c.create_oval(ex - r, cy - r, ex + r, cy + r, fill=fill, outline="")
    if outline:
        c.create_line(cx - w / 2 + r, cy - r, cx + w / 2 - r, cy - r, fill=outline)
        c.create_line(cx - w / 2 + r, cy + r, cx + w / 2 - r, cy + r, fill=outline)
    c.create_text(cx, cy, text=text, fill=fg, font=fnt)


def stage(age):
    return ("baby" if age < 3 else "child" if age < 13 else "teen" if age < 20
            else "adult" if age < 60 else "senior")


def age_frac(a):
    """Share of full adult height: kids grow until 18, seniors shrink a little."""
    return 0.30 + 0.70 * (a / 18.0) ** 0.7 if a < 18 else (1.0 if a < 65 else 0.94)


def draw_person(c, cx, by, H, bw, p, shirt, key, hi):
    """Draw one human standing with feet on y=by, H pixels tall."""
    age = p.age
    seed = sum(ord(ch) for ch in p.name)               # look is tied to the person
    skin = SKINS[seed % 4]
    hair = HAIRS[(seed // 4) % 5]
    pants = PANTS[seed % 3]
    style = (seed // 2) % 3                            # 0 short, 1 long, 2 ponytail
    if key == "age" and age >= 60:
        hair = "#d9d9de"

    head_k, torso_k, tw, wide = 0.19, 0.32, H * 0.25, False
    if key == "weight":
        tw = bw * 0.9 * (0.32 + 0.68 * float(p) / hi)
        head_k, torso_k, wide = 0.17, 0.35, True
    elif key == "age":
        if age < 3:
            head_k, torso_k, tw = 0.36, 0.28, H * 0.42
        elif age < 13:
            head_k, torso_k, tw = 0.26, 0.30, H * 0.30
        elif age < 20:
            head_k, torso_k, tw = 0.21, 0.32, H * 0.27
    tw = max(8, min(tw, bw * 0.92, H * 0.8))
    head_h = max(9, H * head_k)
    head_w = min(head_h * 0.92, bw * 0.86)
    torso_len = H * torso_k
    y0 = by - H
    neck = y0 + head_h
    ttop = neck + H * 0.02
    tbot = ttop + torso_len
    leg_w = max(3, tw * (0.26 if wide else 0.30))
    hand_r = max(2, tw * 0.10)
    shoe = leg_w * 0.95
    outline = shade(shirt, 0.70)

    if style == 1 and not (key == "age" and age < 3):          # long hair behind head
        c.create_oval(cx - head_w * 0.62, y0 + head_h * 0.1, cx + head_w * 0.62,
                      y0 + head_h * 1.5, fill=hair, outline="")
    if style == 2 and not (key == "age" and age < 3):          # ponytail
        c.create_oval(cx + head_w * 0.38, y0 + head_h * 0.18, cx + head_w * 0.85,
                      y0 + head_h * 0.75, fill=hair, outline="")

    # legs + shoes
    for sx in (-1, 1):
        lx = cx + sx * tw * 0.22
        c.create_line(lx, tbot - 3, lx, by - shoe * 0.45, fill=pants, width=leg_w,
                      capstyle="round")
        c.create_oval(lx - shoe * 0.7 + sx * shoe * 0.3, by - shoe * 0.75,
                      lx + shoe * 0.7 + sx * shoe * 0.3, by + shoe * 0.1,
                      fill="#2b2b33", outline="")

    # arms (sleeve + hand)
    reach = H * (0.03 if wide else 0.05)
    hands = []
    for sx in (-1, 1):
        sh = (cx + sx * tw * 0.5, ttop + tw * 0.14)
        hd = (cx + sx * (tw * 0.5 + reach), ttop + torso_len * 0.88)
        hands.append(hd)
        c.create_line(sh[0], sh[1], hd[0], hd[1], fill=shirt,
                      width=max(3, tw * (0.2 if wide else 0.24)), capstyle="round")
        c.create_oval(hd[0] - hand_r, hd[1] - hand_r, hd[0] + hand_r, hd[1] + hand_r,
                      fill=skin, outline="")

    # senior cane (in the right hand)
    if key == "age" and age >= 60:
        hx, hy = hands[1]
        c.create_line(hx, hy, hx + 1, by, fill="#7a4a1e", width=2)
        c.create_arc(hx - 4, hy - 6, hx + 4, hy + 2, start=0, extent=180, style="arc",
                     outline="#7a4a1e", width=2)

    # neck + shirt
    c.create_rectangle(cx - tw * 0.1, neck - 1, cx + tw * 0.1, ttop + 2, fill=skin, outline="")
    if wide:
        c.create_oval(cx - tw / 2, ttop, cx + tw / 2, tbot + torso_len * 0.06,
                      fill=shirt, outline=outline)
    else:
        r = tw * 0.12
        c.create_polygon(cx - tw / 2, ttop + r, cx - tw / 2 + r, ttop,
                         cx + tw / 2 - r, ttop, cx + tw / 2, ttop + r,
                         cx + tw * 0.46, tbot, cx - tw * 0.46, tbot,
                         fill=shirt, outline=outline, smooth=True, splinesteps=8)
        c.create_rectangle(cx - tw * 0.46, tbot - 3, cx + tw * 0.46, tbot,
                           fill="#2b2b33", outline="")                       # belt
    c.create_arc(cx - tw * 0.16, ttop - tw * 0.1, cx + tw * 0.16, ttop + tw * 0.2,
                 start=180, extent=180, style="arc", outline=outline)       # collar

    # ears + head
    ear = max(2, head_h * 0.09)
    for sx in (-1, 1):
        c.create_oval(cx + sx * head_w / 2 - ear, y0 + head_h * 0.55 - ear,
                      cx + sx * head_w / 2 + ear, y0 + head_h * 0.55 + ear,
                      fill=skin, outline="#7a6454")
    box = (cx - head_w / 2, y0, cx + head_w / 2, y0 + head_h)
    c.create_oval(*box, fill=skin, outline="#7a6454")

    # hair / cap
    if key == "age" and age < 3:                                  # baby curl
        c.create_arc(cx - 4, y0 - 5, cx + 4, y0 + 3, start=0, extent=300, style="arc",
                     outline=hair, width=2)
    elif key == "age" and 13 <= age < 20:                         # teen cap
        c.create_arc(*box, start=0, extent=180, fill="#3a7bd5", outline="#2c5fa8")
        c.create_line(cx, y0 + head_h * 0.48, cx + head_w * 0.75, y0 + head_h * 0.48,
                      fill="#2c5fa8", width=max(2, head_h * 0.13), capstyle="round")
    else:
        c.create_arc(*box, start=0, extent=180, fill=hair, outline=hair)
    if key == "age" and 3 <= age < 13:                            # pigtails
        for sx in (-1, 1):
            px = cx + sx * head_w * 0.58
            c.create_oval(px - 3, y0 + head_h * 0.3, px + 3, y0 + head_h * 0.3 + 7,
                          fill=hair, outline="")

    # face
    if head_h >= 14:
        ey = y0 + head_h * 0.58
        er = max(1.3, head_h * 0.06)
        for sx in (-1, 1):
            ex = cx + sx * head_w * 0.2
            c.create_oval(ex - er * 1.5, ey - er * 1.5, ex + er * 1.5, ey + er * 1.5,
                          fill="white", outline="")
            c.create_oval(ex - er, ey - er, ex + er, ey + er, fill="#222", outline="")
            if head_h >= 22:
                c.create_oval(ex - er * 2.4, ey + er * 1.6, ex + er * 0.6, ey + er * 3.4,
                              fill="#ffb8a8", outline="")             # cheek
        if key == "age" and age >= 60:                                # glasses
            for sx in (-1, 1):
                ex = cx + sx * head_w * 0.2
                c.create_oval(ex - er * 2.4, ey - er * 2.4, ex + er * 2.4, ey + er * 2.4,
                              outline="#333")
            c.create_line(cx - head_w * 0.06, ey, cx + head_w * 0.06, ey, fill="#333")
        c.create_arc(cx - head_w * 0.2, y0 + head_h * 0.55, cx + head_w * 0.2,
                     y0 + head_h * 0.86, start=205, extent=130, style="arc",
                     outline="#8a3b3b", width=max(1, head_h * 0.05))


def render_scene(c, w, h, arr, s, key):
    """Draw the whole picture for one step (s is a step dict, or None before start)."""
    c.delete("all")
    n = len(arr)
    sky_top, sky_bot, floor_col, shadow = THEMES[key]
    left, right, top, bottom = (48 if key == "height" else 14), 14, 100, 78
    ground_y = h - bottom
    pedestal = 16 if key == "weight" else 0
    feet_y = ground_y - pedestal
    usable = max(60, feet_y - top)
    bw = (w - left - right) / n
    hi = max(max(float(p) for p in arr), 1e-9)
    fs = 11 if bw >= 44 else 9 if bw >= 30 else 8

    vgradient(c, 0, 0, w, ground_y, sky_top, sky_bot)
    c.create_rectangle(0, ground_y, w, h, fill=floor_col, outline="")
    c.create_line(0, ground_y, w, ground_y, fill=shadow, width=2)

    # legend
    x = 14
    for name, color in (("unsorted", STATE["default"]), ("sorted", STATE["sorted"]),
                        ("i  (slot to fill)", STATE["i"]), ("j  (comparing)", STATE["j"]),
                        ("min_idx", STATE["min"])):
        c.create_oval(x, 10, x + 14, 24, fill=color, outline=shade(color, 0.7))
        c.create_text(x + 20, 17, text=name, anchor="w", font=font(9), fill="#3a4256")
        x += 38 + 6.4 * len(name)
    title, sub = TITLES[key]
    c.create_text(14, 46, anchor="w", text=title, font=font(15, True), fill="#1f2a44")
    c.create_text(14, 68, anchor="w", text=sub, font=font(9), fill="#5c667c")

    if key == "height":                                  # ruler
        step = 10 if hi <= 120 else 20 if hi <= 260 else 50
        v = step
        while v < hi:
            yy = feet_y - v / hi * usable
            c.create_line(left, yy, w - 14, yy, fill=mix(sky_top, "#7f93b8", 0.5), dash=(4, 4))
            c.create_text(left - 6, yy, text=str(v), anchor="e", fill="#6b7790", font=font(8))
            v += step

    for k, p in enumerate(arr):
        cx = left + (k + 0.5) * bw
        if key == "height":
            H = max(44.0, float(p) / hi * usable)
        elif key == "weight":
            H = usable * 0.92
        else:
            H = max(44.0, age_frac(p.age) * usable)

        color, tags = STATE["default"], []
        if s and k < s["sorted"]:
            color = STATE["sorted"]
        if s and k == s["i"]:
            color, tags = STATE["i"], tags + ["i"]
        if s and k == s["m"]:
            color, tags = STATE["min"], tags + ["min"]
        if s and k == s["j"]:
            color, tags = STATE["j"], tags + ["j"]

        # floor spot (coloured while the algorithm is using this person)
        c.create_oval(cx - bw * 0.43, ground_y - 4, cx + bw * 0.43, ground_y + 8,
                      fill=mix(color, floor_col, 0.35) if tags else shadow, outline="")
        if key == "weight":                              # bathroom scale
            c.create_rectangle(cx - bw * 0.46, feet_y, cx + bw * 0.46, ground_y,
                               fill="#f1f1f5", outline="#8a8a98")
            c.create_oval(cx - 5, feet_y + 3, cx + 5, feet_y + 13, fill="white", outline="#8a8a98")
        draw_person(c, cx, feet_y, H, bw, p, color, key, hi)

        label = fmt(p) + (f" {UNITS[key]}" if bw >= 56 else "")
        pill(c, cx, feet_y - H - 14, label, "white", "#1f2a44", font(fs, True), outline="#d5dbe8")
        c.create_text(cx, ground_y + 18, text=str(k), fill="#7a859b", font=font(fs))
        row = ground_y + 34
        if bw >= 34:
            c.create_text(cx, row, text=p.name if bw >= 56 else p.name[:5],
                          fill="#1f2a44", font=font(fs, True))
            row += 15
        if key == "age" and bw >= 52:
            c.create_text(cx, row, text=stage(p.age), fill="#7a6ea8", font=font(fs - 1, italic=True))
            row += 15
        if tags:
            pill(c, cx, row + 3, ",".join(tags), color, "white", font(fs - 1, True))


# ----------------------------------------------------------------------------
# 5. THE GUI
# ----------------------------------------------------------------------------
NAVY, ACCENT, PAGE = "#1f2a44", "#4f6df5", "#eef1f7"
ROLE_COLOR = {"cmp": STATE["j"], "newmin": STATE["min"], "swapcheck": STATE["i"],
              "swap": STATE["i"], "done": STATE["sorted"], "for_i": ACCENT}
KEYWORDS = {"def", "for", "in", "if", "return"}
BUILTINS = {"range", "len"}


class App:
    def __init__(self, root):
        self.root = root
        root.title("Selection Sort Visualizer - People")
        root.geometry("1260x800")
        root.minsize(980, 620)
        root.configure(bg=PAGE)

        fams = set(tkfont.families())
        FONTS["ui"] = next((f for f in ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Arial",
                                         "DejaVu Sans") if f in fams), "Arial")
        FONTS["mono"] = next((f for f in ("Consolas", "Menlo", "DejaVu Sans Mono",
                                           "Courier New") if f in fams), "Courier New")

        self.people = list(DEFAULT_PEOPLE)
        self.key = tk.StringVar(value="height")
        self.data, self.steps, self.idx = [], [], -1
        self.running = False
        self.after_id = None

        self._style()
        self._build_ui()
        self.load_people(self.people)

        root.bind("<Right>", lambda e: None if self._typing() else self.next_step())
        root.bind("<Left>", lambda e: None if self._typing() else self.prev_step())
        root.bind("<space>", self._space)

    # ---------- styling ----------
    def _style(self):
        st = ttk.Style()
        st.theme_use("clam")
        st.configure(".", background=PAGE, font=font(10))
        st.configure("TFrame", background=PAGE)
        st.configure("TLabel", background=PAGE, foreground="#33405a")
        st.configure("TEntry", fieldbackground="white", bordercolor="#cfd6e4", padding=6)
        st.configure("Accent.TButton", background=ACCENT, foreground="white", borderwidth=0,
                     padding=(18, 8), font=font(10, True), focusthickness=0)
        st.map("Accent.TButton", background=[("active", "#3f59d6"), ("pressed", "#3449b8")])
        st.configure("Ghost.TButton", background="white", foreground="#33405a",
                     bordercolor="#cfd6e4", padding=(14, 8), focusthickness=0)
        st.map("Ghost.TButton", background=[("active", "#eef1ff"), ("pressed", "#e0e6fb")])
        st.configure("Seg.Toolbutton", background="white", foreground="#44506a",
                     bordercolor="#cfd6e4", padding=(20, 8), font=font(10, True),
                     focusthickness=0)
        st.map("Seg.Toolbutton",
               background=[("selected", ACCENT), ("active", "#eef1ff")],
               foreground=[("selected", "white")])
        st.configure("Horizontal.TProgressbar", troughcolor="#dbe1ee", background=ACCENT,
                     borderwidth=0, thickness=8)
        st.configure("Horizontal.TScale", background=PAGE, troughcolor="#dbe1ee")

    @staticmethod
    def _card(parent, title=None, dark=False):
        bg = "#1b2033" if dark else "white"
        outer = tk.Frame(parent, bg=bg, highlightbackground="#d3d9e8", highlightthickness=1)
        if title:
            tk.Label(outer, text=title.upper(), bg=bg, fg="#8a94a8", font=font(8, True),
                     anchor="w").pack(fill="x", padx=14, pady=(10, 2))
        return outer

    # ---------- layout ----------
    def _build_ui(self):
        root = self.root
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)

        # header
        head = tk.Frame(root, bg=NAVY)
        head.grid(row=0, column=0, sticky="ew")
        tk.Label(head, text="Selection Sort Visualizer", bg=NAVY, fg="white",
                 font=font(18, True)).pack(side="left", padx=20, pady=(12, 12))
        tk.Label(head, text="watch real Python code sort real people", bg=NAVY, fg="#9fb0d6",
                 font=font(10)).pack(side="left", pady=(8, 0))

        # controls card
        ctl = self._card(root)
        ctl.grid(row=1, column=0, sticky="ew", padx=14, pady=(12, 8))
        r1 = tk.Frame(ctl, bg="white")
        r1.pack(fill="x", padx=14, pady=(12, 6))
        tk.Label(r1, text="People", bg="white", fg="#33405a", font=font(10, True)).pack(side="left")
        self.entry = ttk.Entry(r1, width=62)
        self.entry.pack(side="left", padx=8, fill="x", expand=True)
        self.entry.bind("<Return>", lambda e: self.apply_entry())
        ttk.Button(r1, text="Apply", style="Accent.TButton", command=self.apply_entry).pack(side="left")
        ttk.Button(r1, text="Load CSV...", style="Ghost.TButton", command=self.pick_csv).pack(side="left", padx=6)
        ttk.Button(r1, text="Random", style="Ghost.TButton", command=self.random_data).pack(side="left")

        r2 = tk.Frame(ctl, bg="white")
        r2.pack(fill="x", padx=14, pady=(0, 12))
        tk.Label(r2, text="Sort by", bg="white", fg="#33405a", font=font(10, True)).pack(side="left")
        seg = tk.Frame(r2, bg="white")
        seg.pack(side="left", padx=10)
        for k, label in (("height", "Height (cm)"), ("weight", "Weight (kg)"), ("age", "Age (years)")):
            ttk.Radiobutton(seg, text=label, value=k, variable=self.key,
                            style="Seg.Toolbutton", command=self.rebuild).pack(side="left")
        self.src_label = tk.Label(r2, text="", bg="white", fg="#8a94a8", font=font(9))
        self.src_label.pack(side="right")
        tk.Label(r2, text="format:  name height weight age ;  name height weight age ...",
                 bg="white", fg="#a2abbd", font=font(9)).pack(side="right", padx=12)

        # main area
        pane = tk.PanedWindow(root, orient="horizontal", bg=PAGE, sashwidth=8, bd=0,
                              sashrelief="flat")
        pane.grid(row=2, column=0, sticky="nsew", padx=14)

        left = self._card(pane, "Python code - the executing line is highlighted", dark=True)
        self.code = tk.Text(left, width=48, font=(FONTS["mono"], 11), wrap="none",
                            bg="#1b2033", fg="#dfe5f5", bd=0, highlightthickness=0,
                            padx=10, pady=6, cursor="arrow", spacing1=3, spacing3=3)
        self._fill_code()
        self.code.pack(fill="both", expand=True, padx=4, pady=(0, 8))
        pane.add(left, minsize=360)

        right = tk.Frame(pane, bg=PAGE)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)
        stage_card = self._card(right)
        stage_card.grid(row=0, column=0, sticky="nsew", padx=(6, 0))
        self.canvas = tk.Canvas(stage_card, bg="white", highlightthickness=0, height=380)
        self.canvas.pack(fill="both", expand=True, padx=1, pady=1)
        self.canvas.bind("<Configure>", lambda e: self.draw())

        expl = self._card(right, "What is happening")
        expl.grid(row=1, column=0, sticky="ew", pady=(8, 0), padx=(6, 0))
        body = tk.Frame(expl, bg="white")
        body.pack(fill="x", padx=14, pady=(0, 12))
        self.stripe = tk.Frame(body, bg=ACCENT, width=5)
        self.stripe.pack(side="left", fill="y")
        self.expl = tk.Label(body, text="", justify="left", anchor="nw", bg="white", fg="#1f2a44",
                             font=font(12), height=3, wraplength=600)
        self.expl.pack(side="left", fill="x", expand=True, padx=(10, 0))
        expl.bind("<Configure>", lambda e: self.expl.config(wraplength=max(240, e.width - 60)))

        trk = self._card(right, "Execution tracking")
        trk.grid(row=2, column=0, sticky="ew", pady=(8, 0), padx=(6, 0))
        tiles = tk.Frame(trk, bg="white")
        tiles.pack(fill="x", padx=12, pady=(0, 6))
        self.tile = {}
        for name, color in (("Step", NAVY), ("Comparisons", STATE["j"]), ("Swaps", STATE["i"]),
                            ("i", STATE["i"]), ("j", STATE["j"]), ("min_idx", STATE["min"])):
            f = tk.Frame(tiles, bg="#f4f6fb", padx=12, pady=6)
            f.pack(side="left", fill="x", expand=True, padx=3)
            tk.Label(f, text=name, bg="#f4f6fb", fg="#7a859b", font=font(8, True)).pack(anchor="w")
            v = tk.Label(f, text="-", bg="#f4f6fb", fg=color, font=font(16, True))
            v.pack(anchor="w")
            self.tile[name] = v
        self.order = tk.Label(trk, text="", bg="white", fg="#33405a", anchor="w", justify="left",
                              font=font(10), wraplength=600)
        self.order.pack(fill="x", padx=16, pady=(0, 10))
        trk.bind("<Configure>", lambda e: self.order.config(wraplength=max(240, e.width - 40)))
        pane.add(right, minsize=520)

        # bottom bar
        bar = tk.Frame(root, bg=PAGE)
        bar.grid(row=3, column=0, sticky="ew", padx=14, pady=10)
        self.btn_run = ttk.Button(bar, text="Start", width=9, style="Accent.TButton",
                                  command=self.toggle_run)
        self.btn_run.pack(side="left")
        ttk.Button(bar, text="< Prev", style="Ghost.TButton", command=self.prev_step).pack(side="left", padx=6)
        ttk.Button(bar, text="Next >", style="Ghost.TButton", command=self.next_step).pack(side="left")
        ttk.Button(bar, text="Reset", style="Ghost.TButton", command=self.reset).pack(side="left", padx=6)
        ttk.Label(bar, text="   Speed").pack(side="left")
        self.speed = tk.IntVar(value=5)
        ttk.Scale(bar, from_=1, to=10, variable=self.speed, length=150).pack(side="left", padx=6)
        self.progress = ttk.Progressbar(bar, mode="determinate")
        self.progress.pack(side="left", fill="x", expand=True, padx=(16, 0))

    def _fill_code(self):
        t = self.code
        t.tag_configure("gut", foreground="#4d5878")
        t.tag_configure("kw", foreground="#c792ea")
        t.tag_configure("bi", foreground="#82aaff")
        t.tag_configure("num", foreground="#f78c6c")
        t.tag_configure("fn", foreground="#ffcb6b")
        t.tag_configure("cm", foreground="#6f7b9c")
        t.tag_configure("hl", background="#ffd866", foreground="#101420")
        for n, line in enumerate(SOURCE_LINES, 1):
            t.insert("end", f"{n:>2}  {line}\n")
            t.tag_add("gut", f"{n}.0", f"{n}.4")
            code, hash_at = line, line.find("#")
            if hash_at >= 0:
                code = line[:hash_at]
                t.tag_add("cm", f"{n}.{4 + hash_at}", f"{n}.end")
            for m in re.finditer(r"[A-Za-z_]\w*|\d+", code):
                word, a, b = m.group(), 4 + m.start(), 4 + m.end()
                if word in KEYWORDS:
                    t.tag_add("kw", f"{n}.{a}", f"{n}.{b}")
                elif word in BUILTINS:
                    t.tag_add("bi", f"{n}.{a}", f"{n}.{b}")
                elif word.isdigit():
                    t.tag_add("num", f"{n}.{a}", f"{n}.{b}")
                elif word == "selection_sort":
                    t.tag_add("fn", f"{n}.{a}", f"{n}.{b}")
        t.tag_raise("hl")
        t.configure(state="disabled")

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
        self.progress.config(maximum=len(self.steps))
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
    def _typing(self):
        return self.root.focus_get() is self.entry

    def _space(self, event):
        if self._typing():
            return None
        self.toggle_run()
        return "break"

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
        self.after_id = self.root.after(1150 - int(self.speed.get()) * 100, self.tick)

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
                         "Ready. Press Start (or Space) to run, or Next (Right arrow) "
                         "to go one operation at a time.")
        self.stripe.config(bg=ROLE_COLOR.get(s["role"], ACCENT) if s else ACCENT)

        total = len(self.steps)
        arr = s["arr"] if s else self.data
        self.tile["Step"].config(text=f"{self.idx + 1}/{total}")
        self.tile["Comparisons"].config(text=str(s["comps"] if s else 0))
        self.tile["Swaps"].config(text=str(s["swaps"] if s else 0))
        for name, k in (("i", "i"), ("j", "j"), ("min_idx", "m")):
            self.tile[name].config(text="-" if not s or s[k] is None else str(s[k]))
        finished = self.idx == total - 1
        self.order.config(
            text=("Finished - sorted by " if finished else "Current order by ")
            + f"{self.key.get()}:  " + "  <  ".join(p.name for p in arr),
            fg="#2f8f4e" if finished else "#33405a")
        self.progress.config(value=self.idx + 1)
        self.draw()

    def draw(self):
        c = self.canvas
        w, h = max(c.winfo_width(), 300), max(c.winfo_height(), 300)
        s = self.steps[self.idx] if self.idx >= 0 else None
        arr = s["arr"] if s else self.data
        if arr:
            render_scene(c, w, h, arr, s, self.key.get())


if __name__ == "__main__":
    tk_root = tk.Tk()
    App(tk_root)
    tk_root.mainloop()
