"""Build the paper's tables (paper/tables/*.tex) and figures (paper/figures/*.pdf) from
the result files in results/. Run from the repository root:

    python paper/build_assets.py

Tables or figures whose results are missing are skipped with a message.
"""
from __future__ import annotations

import gzip
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
TAB = os.path.join(ROOT, "paper", "tables")
FIG = os.path.join(ROOT, "paper", "figures")
sys.path.insert(0, ROOT)
# The 3-player PSRO run: phase 3, continued past iteration 4 when results/phase3_more exists.
RUN3 = "phase3_more" if os.path.exists(os.path.join(RES, "phase3_more", "psro.json")) else "phase3"

PARAMS = ["cash_reserve", "base_value", "set_bonus", "block_bonus", "build_reserve",
          "trade_margin", "jail_exit"]
SYMBOL = {"cash_reserve": "$R$", "base_value": r"$\beta$", "set_bonus": r"$\sigma$",
          "block_bonus": r"$\kappa$", "build_reserve": "$B$", "trade_margin": r"$\mu$",
          "jail_exit": "$J$"}


def load(*parts):
    path = os.path.join(RES, *parts)
    if not os.path.exists(path):
        return None
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt") as f:
        return json.load(f)


def pct(x):
    return f"{100 * x:.1f}"


def minus(text):
    import re
    return re.sub(r"-0\.0(?!\d)", "0.0", text).replace("-", "$-$")


def ci(lo, hi, signed=False):
    f = "{:+.1f}" if signed else "{:.1f}"
    return minus(f"[{f.format(100 * lo)}, {f.format(100 * hi)}]")


def signed(x):
    return minus(f"{100 * x:+.1f}")


def tex_name(n):
    return n.replace("_", r"\_")


def mixture_text(mix, threshold=0.01):
    items = sorted(((n, w) for n, w in mix.items() if w >= threshold), key=lambda t: -t[1])
    return ", ".join(f"{tex_name(n)} {100 * w:.0f}\\%" for n, w in items)


def write(name, lines):
    os.makedirs(TAB, exist_ok=True)
    with open(os.path.join(TAB, name), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", name)


def p_text(p):
    if p < 1e-4:
        return r"$<10^{-4}$"
    return f"{p:.2g}" if p < 0.1 else f"{p:.2f}"


# ============================================================================ tables
def table_presets():
    a = load("phase2", "analysis.json")
    if a is None:
        return print("skip presets")
    rows = sorted(a["strategies"], key=lambda r: -r["vs_uniform"])
    L = [r"\begin{tabular}{@{}lccc@{}}", r"\toprule",
         r"Strategy & Win \% vs uniform mix & $\alpha$-Rank mass & Regret if all play it (pts) \\",
         r"\midrule"]
    for r in rows:
        mass = r["alpharank"]
        mass_txt = f"{mass:.3f}" if mass >= 5e-4 else "0.000"
        L.append(f"{tex_name(r['name'])} & {pct(r['vs_uniform'])} {ci(*r['vs_uniform_ci'])} & "
                 f"{mass_txt} & {pct(r['pure_regret'])} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    write("presets.tex", L)


def eval_rows(pools, names, baseline="Builder"):
    """One row per candidate: win % and difference to the baseline in each pool."""
    out = []
    for n in names:
        cells = []
        for e in pools:
            c = e["candidates"].get(n)
            if c is None:
                cells += ["--", "--"]
                continue
            cells.append(pct(c["win_rate"]))
            if n == baseline:
                cells.append("--")
            else:
                star = "" if c["p_holm"] < 0.05 else r"$^{\circ}$"
                cells.append(f"{signed(c['diff'])} {ci(*c['diff_ci'], signed=True)}{star}")
        out.append(f"{tex_name(n)} & " + " & ".join(cells) + r" \\")
    return out


def table_eval3():
    e = load(RUN3, "evaluation.json")
    if e is None:
        return print("skip eval3")
    pools = [e["core"], e["holdout"], e["equilibrium"]]
    order = sorted(e["holdout"]["candidates"], key=lambda n: -e["holdout"]["candidates"][n]["win_rate"])
    L = [r"\begin{tabular}{@{}lcccccc@{}}", r"\toprule",
         r"& \multicolumn{2}{c}{Core presets} & \multicolumn{2}{c}{Held-out pool} & \multicolumn{2}{c}{3-player equilibrium} \\",
         r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}",
         r"Strategy & Win \% & $-$ Builder & Win \% & $-$ Builder & Win \% & $-$ Builder \\", r"\midrule"]
    L += eval_rows(pools, order)
    L += [r"\bottomrule", r"\end{tabular}"]
    write("eval3.tex", L)


def table_eval4(run="phase3_4p_1000"):
    e = load(run, "evaluation.json")
    if e is None:
        return print("skip eval4")
    pools = [e["core"], e["holdout"], e["equilibrium"]]
    order = sorted(e["holdout"]["candidates"], key=lambda n: -e["holdout"]["candidates"][n]["win_rate"])
    L = [r"\begin{tabular}{@{}lcccccc@{}}", r"\toprule",
         r"& \multicolumn{2}{c}{Core presets} & \multicolumn{2}{c}{Held-out pool} & \multicolumn{2}{c}{4-player equilibrium} \\",
         r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}",
         r"Strategy & Win \% & $-$ Builder & Win \% & $-$ Builder & Win \% & $-$ Builder \\", r"\midrule"]
    L += eval_rows(pools, order)
    L += [r"\bottomrule", r"\end{tabular}"]
    write("eval4.tex", L)


def table_psro(run4="phase3_4p_1000"):
    s3 = load(RUN3, "psro.json")
    s4 = load(run4, "psro.json")
    s4_old = load("phase3_4p", "psro.json")
    if s3 is None:
        return print("skip psro")
    L = [r"\begin{tabular}{@{}clcc@{}}", r"\toprule",
         r"Iteration & Equilibrium before the step & Search start & Gain of the response (pts) \\",
         r"\midrule",
         r"\multicolumn{4}{@{}l}{\emph{3 players, 900 games per profile}} \\"]
    for s in s3:
        L.append(f"{s['iteration']} & {mixture_text(s['mixture'])} & {tex_name(s['start'])} & "
                 f"{signed(s['response_gain'])} {ci(*s['response_gain_ci'], signed=True)} \\\\")
    for label, steps in (("4 players, 400 games per profile (first run)", s4_old),
                         ("4 players, 1000 games per profile", s4)):
        if steps is None:
            continue
        L += [r"\midrule", rf"\multicolumn{{4}}{{@{{}}l}}{{\emph{{{label}}}}} \\"]
        for s in steps:
            L.append(f"{s['iteration']} & {mixture_text(s['mixture'])} & {tex_name(s['start'])} & "
                     f"{signed(s['response_gain'])} {ci(*s['response_gain_ci'], signed=True)} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    write("psro.tex", L)


def table_check(run4="phase3_4p_1000"):
    c = load(run4, "check.json")
    if c is None:
        return print("skip check")
    rows = [("3", "4", 3, c["3p"]), ("4", "4", 4, c["4p"])]
    c3 = load("phase3_more", "check.json")
    if c3 is not None:
        rows.insert(1, ("3", str(len(load("phase3_more", "psro.json"))), 3, c3))
    L = [r"\begin{tabular}{@{}ccp{4.1cm}ccc@{}}", r"\toprule",
         r"Players & Iterations & Equilibrium checked & Response win \% & $-$ fair share & "
         r"$-$ main eq.\ strategy \\", r"\midrule"]
    for n_txt, it, n, d in rows:
        r = d["evaluation"]["candidates"]["Response"]
        fair = 1 / n
        L.append(f"{n_txt} & {it} & {mixture_text(d['mixture'])} & {pct(r['win_rate'])} & "
                 f"{signed(r['win_rate'] - fair)} {ci(r['ci'][0] - fair, r['ci'][1] - fair, signed=True)} & "
                 f"{signed(r['diff'])} {ci(*r['diff_ci'], signed=True)} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    write("check.tex", L)


def table_rules():
    variants = [("3p", "3 players"), ("3p-no-trading", "no trading"),
                ("3p-first-bankruptcy", "first bankruptcy ends"), ("4p", "4 players")]
    data = {k: load("phase3", f"robustness_{k}.json") for k, _ in variants}
    if any(v is None for v in data.values()):
        return print("skip rules")
    names = data["3p"]["names"]
    L = [r"\begin{tabular}{@{}l" + "c" * len(variants) + r"@{}}", r"\toprule",
         "Strategy & " + " & ".join(t for _, t in variants) + r" \\", r"\midrule"]
    for n in names:
        cells = []
        for k, _ in variants:
            row = next(r for r in data[k]["analysis"]["strategies"] if r["name"] == n)
            w = data[k]["equilibrium"].get(n, 0.0)
            mark = rf" \textbf{{({100 * w:.0f}\%)}}" if w >= 0.01 else ""
            cells.append(pct(row["vs_uniform"]) + mark)
        L.append(f"{tex_name(n)} & " + " & ".join(cells) + r" \\")
    L += [r"\midrule", "Fair share & 33.3 & 33.3 & 33.3 & 25.0 \\\\", r"\bottomrule", r"\end{tabular}"]
    write("rules.tex", L)


def table_params(run4="phase3_4p_1000"):
    from monopoly_sim import PRESETS
    rows = [("Builder (preset)", dict(zip(PARAMS, PRESETS["Builder"].as_vector())))]
    for s in load(RUN3, "psro.json") or []:
        rows.append((s["response_name"], s["response"]))
    r = load("phase3", "robust.json")
    if r:
        rows.append(("Robust", r["params"]))
    for s in load(run4, "psro.json") or []:
        rows.append((s["response_name"], s["response"]))
    L = [r"\begin{tabular}{@{}l" + "r" * len(PARAMS) + r"@{}}", r"\toprule",
         "Strategy & " + " & ".join(SYMBOL[p] for p in PARAMS) + r" \\", r"\midrule"]
    final = set()
    for path in ((RUN3, "check.json"), (run4, "check.json")):
        c = load(*path)
        if c is not None:
            final |= set(c["mixture"] if "mixture" in c else c["4p"]["mixture"])
    previous = None
    for name, d in rows:
        group = "4p" if name.startswith("PSRO4P") else "3p"
        if previous is not None and group != previous:
            L.append(r"\midrule")
        previous = group
        vals = [f"{d[p]:.0f}" if p in ("cash_reserve", "build_reserve") else f"{d[p]:.2f}" for p in PARAMS]
        label = rf"\textbf{{{tex_name(name)}}}" if name in final else tex_name(name)
        L.append(f"{label} & " + " & ".join(vals) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    write("params.tex", L)


def table_transfer():
    t = load("mechanism", "transfer.json")
    if t is None:
        return print("skip transfer")
    a3, a4 = t["eq3-3"]["candidates"], t["eq4-4"]["candidates"]
    L = [r"\begin{tabular}{@{}lcccc@{}}", r"\toprule",
         r"& \multicolumn{2}{c}{3 players vs \eqthree} & \multicolumn{2}{c}{4 players vs \eqfour} \\",
         r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
         r"Strategy & Win \% & Norm.\ share & Win \% & Norm.\ share \\", r"\midrule"]
    previous = None
    for n in a3:
        group = "4p" if n.startswith("PSRO4P") else ("3p" if n.startswith("PSRO") else "other")
        if previous is not None and group != previous:
            L.append(r"\midrule")
        previous = group
        a, b = a3[n], a4[n]
        L.append(f"{tex_name(n)} & {pct(a['win_rate'])} {ci(*a['ci'])} & {3 * a['win_rate']:.2f} & "
                 f"{pct(b['win_rate'])} {ci(*b['ci'])} & {4 * b['win_rate']:.2f} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    write("transfer.tex", L)


MECH_COLS = [("acquired", "Props.", 1), ("decline_rate", "Declined", 2), ("auction_share", "Via auction", 2),
             ("auction_price_ratio", "Auction price", 2), ("trade_cash", "Trade cash", 0), ("p_set", "P(set)", 2),
             ("rent_received", "Rent in", 0), ("p_bankrupt", "P(bankrupt)", 2)]


def table_factorial():
    f = load("mechanism", "factorial.json")
    cfg = load("mechanism", "config.json")
    if f is None or cfg is None:
        return print("skip factorial")
    sizes = cfg["settings"]["sizes"]
    focal = list(f["eq3-3"]["candidates"])
    k = len(sizes)
    L = [r"\begin{tabular}{@{}l" + "c" * (2 * k) + r"@{}}", r"\toprule",
         rf"& \multicolumn{{{k}}}{{c}}{{Opponents from \eqthree}} & \multicolumn{{{k}}}{{c}}{{Opponents from \eqfour}} \\",
         rf"\cmidrule(lr){{2-{k + 1}}}\cmidrule(lr){{{k + 2}-{2 * k + 1}}}",
         "Players & " + " & ".join(str(n) for n in sizes * 2) + r" \\", r"\midrule"]
    for name in focal:
        cells = [f"{f[f'{pop}-{n}']['candidates'][name]['norm']:.2f}" for pop in ("eq3", "eq4") for n in sizes]
        L.append(f"{tex_name(name)} & " + " & ".join(cells) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    write("factorial.tex", L)


def stacked(text):
    """A column header on two lines, split at its first space."""
    if " " not in text:
        return text
    a, b = text.split(" ", 1)
    return rf"\begin{{tabular}}[b]{{@{{}}c@{{}}}}{a}\\{b}\end{{tabular}}"


def table_mechanism():
    f = load("mechanism", "factorial.json")
    cfg = load("mechanism", "config.json")
    if f is None or cfg is None:
        return print("skip mechanism")
    m3, m4 = cfg["main"]["eq3"][0], cfg["main"]["eq4"][0]
    width = len(MECH_COLS) + 2
    L = [r"\begin{tabular}{@{}l" + "r" * (len(MECH_COLS) + 1) + r"@{}}", r"\toprule",
         "Seat & " + " & ".join(stacked(t) for t in ["Norm. share"] + [c[1] for c in MECH_COLS]) + r" \\"]
    cells = [("eq3-3", r"3 players vs \eqthree"), ("eq3-4", r"4 players vs \eqthree"),
             ("eq4-3", r"3 players vs \eqfour"), ("eq4-4", r"4 players vs \eqfour"),
             ("eq3-3-notrade", r"3 players vs \eqthree, no trading")]
    for key, label in cells:
        if key not in f:
            continue
        cand = f[key]["candidates"]
        L += [r"\midrule", rf"\multicolumn{{{width}}}{{@{{}}l}}{{\emph{{{label}}}}} \\"]
        rows = [(m3, cand[m3]["norm"], cand[m3]["seat"]), (m4, cand[m4]["norm"], cand[m4]["seat"]),
                ("opponents", None, cand[m3]["opponents"])]
        for name, norm, st in rows:
            vals = ["--" if norm is None else f"{norm:.2f}"]
            for col, _, d in MECH_COLS:
                v = st[col]
                vals.append("--" if v is None else minus(f"{v:.{d}f}"))
            L.append(f"\\quad {tex_name(name)} & " + " & ".join(vals) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    write("mechanism.tex", L)


def table_swaps():
    s = load("mechanism", "swaps.json")
    cfg = load("mechanism", "config.json")
    if s is None or cfg is None:
        return print("skip swaps")
    m3, p3 = cfg["main"]["eq3"]
    m4, p4 = cfg["main"]["eq4"]
    keys = list(s)
    swaps = PARAMS + ["cash_reserve+base_value"]
    L = [r"\begin{tabular}{@{}lcc" + "c" * (2 * len(keys)) + r"@{}}", r"\toprule",
         rf"& & & \multicolumn{{{len(keys)}}}{{c}}{{{tex_name(m3)} with {tex_name(m4)}'s value}} & "
         rf"\multicolumn{{{len(keys)}}}{{c}}{{{tex_name(m4)} with {tex_name(m3)}'s value}} \\",
         rf"\cmidrule(lr){{4-{3 + len(keys)}}}\cmidrule(lr){{{4 + len(keys)}-{3 + 2 * len(keys)}}}",
         rf"Parameter & {tex_name(m3)} & {tex_name(m4)} & "
         + " & ".join(f"{s[k]['num_players']} players" for k in keys) * 1 + " & "
         + " & ".join(f"{s[k]['num_players']} players" for k in keys) + r" \\", r"\midrule"]
    for p in swaps:
        if "+" in p:
            label, a, b = r"$R$ and $\beta$", "", ""
        else:
            label = SYMBOL[p]
            fmt = "{:.0f}" if p in ("cash_reserve", "build_reserve") else "{:.2f}"
            a, b = fmt.format(p3[p]), fmt.format(p4[p])
        cells = []
        for base in (m3, m4):
            for k in keys:
                r = s[k]["rows"][f"{base}|{p}"]
                star = r"$^{\ast}$" if r["p_holm"] < 0.05 else ""
                cells.append(f"{signed(r['diff'])}{star}")
        L.append(f"{label} & {a} & {b} & " + " & ".join(cells) + r" \\")
    base_line = []
    for base in (m3, m4):
        for k in keys:
            base_line.append(pct(s[k]["rows"][base]["win_rate"]))
    L += [r"\midrule", r"Unchanged (win \%) & & & " + " & ".join(base_line) + r" \\",
          r"\bottomrule", r"\end{tabular}"]
    write("swaps.tex", L)


# ============================================================================ figures
def setup_mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "legend.fontsize": 7,
        "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
        "axes.spines.right": False, "axes.edgecolor": "#666666", "axes.linewidth": 0.6,
        "xtick.color": "#666666", "ytick.color": "#666666", "axes.labelcolor": "#191919",
        "text.color": "#191919", "grid.color": "#e6e6e6", "grid.linewidth": 0.6,
        "pdf.fonttype": 42, "font.family": "serif",
    })
    return plt


SERIES = ["#257de0", "#f47230", "#00b894"]   # blue, orange, aqua (validated slots 1-3)


def figure_psro(run4="phase3_4p_1000"):
    s3, s4 = load(RUN3, "psro.json"), load(run4, "psro.json")
    if s3 is None or s4 is None:
        return print("skip fig_psro")
    check = load(run4, "check.json") or {}
    # A check tests the equilibrium that the next PSRO iteration responds to: draw it there.
    checks = {"3p": [(5, check.get("3p"))], "4p": [(len(s4) + 1, check.get("4p"))]}
    c3 = load("phase3_more", "check.json")
    if c3 is not None and RUN3 == "phase3_more":
        checks["3p"].append((len(s3) + 1, c3))
    plt = setup_mpl()
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.1), sharey=True,
                             gridspec_kw={"width_ratios": [len(s3) + 1, len(s4) + 1]})
    for ax, steps, n, key in ((axes[0], s3, 3, "3p"), (axes[1], s4, 4, "4p")):
        it = [s["iteration"] for s in steps]
        g = [100 * s["response_gain"] for s in steps]
        lo = [100 * (s["response_gain"] - s["response_gain_ci"][0]) for s in steps]
        hi = [100 * (s["response_gain_ci"][1] - s["response_gain"]) for s in steps]
        ax.axhline(0, color="#999999", lw=0.8, ls="--", zorder=0)
        ax.errorbar(it, g, yerr=[lo, hi], color=SERIES[0], marker="o", ms=4, lw=1.5, capsize=2,
                    label="PSRO response vs current equilibrium")
        fair = 1 / n
        first = True
        for x, d in checks[key]:
            if d is None:
                continue
            r = d["evaluation"]["candidates"]["Response"]
            ax.errorbar([x + 0.15], [100 * (r["win_rate"] - fair)],
                        yerr=[[100 * (r["win_rate"] - r["ci"][0])], [100 * (r["ci"][1] - r["win_rate"])]],
                        color=SERIES[1], marker="s", ms=4, lw=0, elinewidth=1.5, capsize=2,
                        label="independent check ($10^4$ games)" if first else None)
            first = False
        xs = list(range(1, max(it + [x for x, _ in checks[key]]) + 1))
        ax.set_xticks(xs)
        ax.set_xlim(0.5, xs[-1] + 0.5)
        ax.set_title(f"{n} players")
        ax.set_xlabel("PSRO iteration")
        ax.grid(axis="y")
    axes[0].set_ylabel("Gain over fair share (pts)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.08))
    fig.tight_layout()
    os.makedirs(FIG, exist_ok=True)
    fig.savefig(os.path.join(FIG, "psro.pdf"), bbox_inches="tight")
    print("wrote figures/psro.pdf")


def figure_factorial():
    f = load("mechanism", "factorial.json")
    cfg = load("mechanism", "config.json")
    if f is None or cfg is None:
        return print("skip fig_factorial")
    plt = setup_mpl()
    sizes = cfg["settings"]["sizes"]
    eq3 = cfg["equilibria"]["eq3"]
    m4 = cfg["main"]["eq4"][0]

    def series(pop, names):
        """Normalised share of a player who draws its strategy from ``names`` (weights)."""
        out = []
        for n_players in sizes:
            cand = f[f"{pop}-{n_players}"]["candidates"]
            out.append([sum(w * cand[n][key] if key == "norm" else w * cand[n]["norm_ci"][key]
                            for n, w in names.items()) for key in ("norm", 0, 1)])
        return [r[0] for r in out], [r[1] for r in out], [r[2] for r in out]

    shown = [("eq3 (mixture)", eq3), (m4 + " (eq4)", {m4: 1.0}),
             ("Builder", {"Builder": 1.0})]
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.3), sharey=True)
    for ax, pop, title in ((axes[0], "eq3", "Opponents drawn from eq3"),
                           (axes[1], "eq4", "Opponents drawn from eq4")):
        ax.axhline(1, color="#999999", lw=0.8, ls="--", zorder=0)
        for k, (label, names) in enumerate(shown):
            y, lo, hi = series(pop, names)
            ax.fill_between(sizes, lo, hi, color=SERIES[k], alpha=0.15, lw=0)
            ax.plot(sizes, y, color=SERIES[k], marker="os^"[k], ms=4, lw=1.5, label=label)
        ax.set_title(title)
        ax.set_xticks(sizes)
        ax.set_xlabel("Players at the table")
        ax.grid(axis="y")
    axes[0].set_ylabel("Win share × players (1 = fair)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.08))
    fig.tight_layout()
    os.makedirs(FIG, exist_ok=True)
    fig.savefig(os.path.join(FIG, "factorial.pdf"), bbox_inches="tight")
    print("wrote figures/factorial.pdf")


if __name__ == "__main__":
    for fn in (table_presets, table_eval3, table_eval4, table_psro, table_check, table_rules,
               table_params, table_transfer, table_mechanism, table_factorial, table_swaps, figure_psro,
               figure_factorial):
        fn()
