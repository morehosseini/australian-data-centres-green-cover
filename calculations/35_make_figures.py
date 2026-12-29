"""Draw the five manuscript figures and the supplementary gallery from the saved results.

Reads only from `calculations/results/`. Writes PNG (600 dpi) and PDF files, 16 cm wide, to
`manuscript_v3/figures/` or to the folder given with `--out`.

Figure 1  Study procedure: stages, inputs, what was done, outputs.
Figure 2  From image to measurement: one data centre and one typical neighbour.
Figure 3  Green cover rank of each data centre within its own industrial neighbours.
Figure 4  What a low, middle and high rank look like in the satellite images.
Figure 5  Green cover rank and tree canopy rank at the sites with canopy data.
Figure S1 Satellite image and green cover of all 19 data centres.

The images come from `results/image_examples.npz`, made by `39_extract_image_examples.py`.

Every plotted number is read from a result file. Counts written in Figure 1 are taken from, or checked
against, the result files where a file holds them. The counts held elsewhere (search records and register
entries) are listed in TYPED_COUNTS with their source.

Needs matplotlib, which is not part of the analysis environment; see `requirements-figures.txt`.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager, patheffects  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
DEFAULT_OUT = HERE.parent / "manuscript_v3" / "figures"

CM = 1 / 2.54
WIDTH_CM = 16.0
PT_CM = 2.54 / 72

INK = "#191919"
INK_2 = "#595959"
GRID = "#dedede"
RULE = "#8c8c8c"
NAVY = "#0e3d7e"
TINT = "#e6eef8"
BLUE = "#2370cd"     # green cover
ORANGE = "#e76624"   # tree canopy
BAND = "#cfcfcf"     # range expected by chance

STATES = [("VIC", "Victoria"), ("NSW", "New South Wales"), ("ACT", "Australian Capital Territory")]
DISPLAY_NAME = {"Fujitsu Noble Park North": "Dataspace Noble Park North"}

# Not held in calculations/results/. Sources: data/literature_prisma_summary.json (combined_raw,
# unique_screened) and the rows of 03_Master_Site_Disposition_v3.csv.
TYPED_COUNTS = {"records_found": 604, "records_screened": 385, "register_entries": 61}


# ---------------------------------------------------------------- data

def read_csv(name):
    with open(RES / name, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def read_json(name):
    with open(RES / name, encoding="utf-8") as f:
        return json.load(f)


def close(a, b, tol=0.06):
    assert abs(a - b) <= tol, f"{a} and {b} differ"


def load():
    sites = read_csv("gate5_site_profiles.csv")
    analysis = read_json("gate5_complete_analysis.json")
    later = read_json("gate5_post_review_checks.json")
    audit = read_json("audit_90_summary.json")
    primary = analysis["official_gate5_run_paper1_analysis"]["primary_summer_2025_26"]

    d = {"sites": sites, "n_sites": len(sites)}
    d["by_state"] = {code: sum(s["state"] == code for s in sites) for code, _ in STATES}
    assert d["n_sites"] == primary["n_sites"] == sum(d["by_state"].values())

    # Overall mean rank and the range expected by chance
    ranks = [float(s["rank_sum26_pct"]) for s in sites]
    d["mean_rank"] = primary["observed_mean_rank"]
    d["chance"] = primary["null_95ci"]
    d["draws"] = primary["n_draws"]
    close(sum(ranks) / len(ranks), d["mean_rank"])

    # Sites with canopy data
    canopy = [s for s in sites if s["rank_woody_pct"] != ""]
    d["canopy"] = canopy
    g, c = later["green_cover_canopy_sites_summer_2025_26"], later["canopy_gt3m_all_11"]
    assert len(canopy) == g["n_sites"] == c["n_sites"]
    assert {s["site"] for s in canopy} == set(later["sites_with_canopy_data"])
    d["mean_green_canopy_sites"] = g["observed_mean_rank"]
    d["mean_canopy"] = c["observed_mean_rank"]
    close(sum(float(s["rank_sum26_pct"]) for s in canopy) / len(canopy), d["mean_green_canopy_sites"])
    close(sum(float(s["rank_woody_pct"]) for s in canopy) / len(canopy), d["mean_canopy"])
    years = {int(y) for s in canopy for y in re.findall(r"20\d\d", s["lidar_source"])}
    d["canopy_years"] = (min(years), max(years))

    # Industrial neighbours of the study sites: all eligible, and those with enough clear images
    names = {s["site"] for s in sites}
    eligible = set()
    for path in sorted(glob.glob(str(RES / "national_candidates_*_5km.csv"))):
        for r in read_csv(Path(path).name):
            if r["site"] in names and r["built_overture_strict"] == "True":
                eligible.add(r["property_id"])
    used, per_site = set(), dict.fromkeys(names, 0)
    for r in read_csv("gate5_sentinel2_parcel_medians.csv"):
        if (r["season"] == "summer_2025_26" and r["role"] == "comparator"
                and r["built_overture_strict"] == "True"):
            used.add(r["property_id"])
            per_site[r["site"]] += 1
    assert used <= eligible
    for s in sites:
        assert per_site[s["site"]] == int(s["n_comp_strict_sum26"]), s["site"]
    dropped = {r["property_id"] for r in read_csv("gate5_dropped_low_date_parcels.csv")
               if r["season"] == "summer_2025_26"}
    assert eligible - used <= dropped
    d["n_eligible"], d["n_used"] = len(eligible), len(used)

    d["n_audit"] = sum(v["n"] for v in audit["pooled_unweighted"].values())
    d["n_seasons"] = len({r["season"] for r in read_csv("gate5_sentinel2_parcel_medians.csv")})

    # Typical error (RMSE) of satellite green cover with the endmembers used in the study
    melb = read_json("check1_melbourne_summary.json")["held_out_fold_b_evaluation"]["pure_endmembers_park_mean"]
    syd = read_json("check2_sydney_summary.json")["vs_nsw_2022_all_veg_pct_primary_biophysical_match"]
    d["rmse"] = sorted([melb["rmse_pp"], syd["pure_em_rmse_pp"]])
    return d


# ---------------------------------------------------------------- style

def set_style():
    available = {f.name for f in font_manager.fontManager.ttflist}
    wanted = ["Times New Roman", "Liberation Serif", "Tinos", "STIX Two Text", "STIXGeneral"]
    family = next((f for f in wanted if f in available), "DejaVu Serif")
    plt.rcParams.update({
        "font.family": family, "font.size": 9, "text.color": INK, "axes.labelcolor": INK,
        "axes.edgecolor": RULE, "axes.linewidth": 0.6, "xtick.color": INK, "ytick.color": INK,
        "pdf.fonttype": 42, "figure.facecolor": "white", "savefig.facecolor": "white",
        "axes.unicode_minus": True,
    })
    return family


def save(fig, out, stem):
    """Save at the exact figure size, so that point sizes hold at 16 cm width."""
    fig.savefig(out / f"{stem}.png", dpi=600)
    fig.savefig(out / f"{stem}.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def canvas(height_cm):
    """A figure with one axes whose units are centimetres, origin at the top left."""
    fig = plt.figure(figsize=(WIDTH_CM * CM, height_cm * CM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, WIDTH_CM)
    ax.set_ylim(height_cm, 0)
    ax.axis("off")
    return fig, ax


# ---------------------------------------------------------------- Figure 1

def text_width(fig, s, size, weight):
    t = fig.text(0, 0, s, fontsize=size, fontweight=weight)
    w = t.get_window_extent(fig.canvas.get_renderer()).width / fig.dpi * 2.54
    t.remove()
    return w


def wrap(fig, s, width, size, weight="normal"):
    if "\n" in s:
        return [line for part in s.split("\n") for line in wrap(fig, part, width, size, weight)]
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if cur and text_width(fig, trial, size, weight) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur]


def figure_1(d, out):
    v, n, a = (d["by_state"][k] for k in ("VIC", "NSW", "ACT"))
    t = TYPED_COUNTS
    lo, hi = d["rmse"]
    seasons = {3: "three"}[d["n_seasons"]]
    n_can = len(d["canopy"])
    stages = [
        ("Literature search",
         f"Scopus and Web of Science records ({t['records_found']})",
         f"Duplicates removed; {t['records_screened']} records screened",
         "Research gap and research questions"),
        ("Site selection",
         "National register and two directories; property boundaries; zoning; land development dates",
         f"{t['register_entries']} candidate entries screened against five eligibility rules",
         f"{d['n_sites']} operating data centres\n(Victoria {v}, New South Wales {n}, ACT {a})"),
        ("Protocol registration",
         "Site list; neighbour rules; methods; analysis code",
         "Registered on the Open Science Framework before any vegetation was measured at the study properties",
         "Time-stamped protocol"),
        ("Industrial neighbours",
         "Property boundaries; zoning; building footprints",
         f"Same zone group, similar size, within 5 km; one reviewer checked the use of {d['n_audit']} properties",
         f"{d['n_eligible']:,} eligible neighbours; {d['n_used']:,} had enough clear images in the main season"),
        ("Validation",
         "Aerial infrared imagery (Melbourne); government vegetation map (Sydney) and tree canopy map (Canberra)",
         "Satellite estimates compared with reference data at places outside the study",
         "Measured accuracy of green cover in Melbourne, Sydney and Canberra"),
        ("Measurement",
         f"Sentinel-2 images over {seasons} seasons; open tree canopy maps",
         "Cloud masking, corrected for bright roofs; green cover per property; "
         f"tree canopy at {n_can} sites and their neighbours",
         "Green cover for each property; tree canopy where open maps exist"),
        ("Statistical comparison",
         "Measurements for data centres and neighbours",
         f"Percentile ranks; {d['draws']:,} spatial permutations; robustness checks",
         "Answers to the three research questions; open repository"),
    ]

    size, lead, pad = 9.0, 9.0 * 1.17 * PT_CM, 0.17
    gap_x, gap_y, head_h, top = 0.21, 0.30, 0.55, 0.05
    widths = [3.02, 3.72, 4.45]
    widths.append(WIDTH_CM - 0.1 - sum(widths) - 3 * gap_x)
    xs = [0.05]
    for w in widths[:-1]:
        xs.append(xs[-1] + w + gap_x)

    probe, _ = canvas(10)
    rows = []
    for i, cells in enumerate(stages):
        lines = [wrap(probe, cells[0], widths[0] - 0.62 - 2 * pad, size, "bold")]
        lines += [wrap(probe, c, w - 2 * pad, size) for c, w in zip(cells[1:], widths[1:])]
        rows.append((lines, max(len(x) for x in lines) * lead + 2 * pad))
    plt.close(probe)

    height = top + head_h + sum(h for _, h in rows) + gap_y * (len(rows) - 1) + 0.08
    fig, ax = canvas(height)
    for x, w, label in zip(xs, widths, ("Stage", "Inputs", "What was done", "Output or deliverable")):
        ax.text(x + pad, top + 0.22, label, fontsize=9.5, fontweight="bold", va="center")
    ax.plot([xs[0], xs[-1] + widths[-1]], [top + head_h - 0.12] * 2, color=INK, lw=0.8)

    y = top + head_h
    for i, (lines, h) in enumerate(rows):
        mid = y + h / 2
        for j, (x, w) in enumerate(zip(xs, widths)):
            face, edge = (NAVY, NAVY) if j == 0 else (TINT, NAVY) if j == 3 else ("white", "#b5b5b5")
            ax.add_patch(FancyBboxPatch((x + 0.06, y + 0.06), w - 0.12, h - 0.12, facecolor=face, edgecolor=edge,
                                        lw=0.6, boxstyle="round,pad=0.06,rounding_size=0.08"))
            tx = x + pad + (0.62 if j == 0 else 0)
            y0 = mid - (len(lines[j]) - 1) / 2 * lead
            for k, line in enumerate(lines[j]):
                ax.text(tx, y0 + k * lead, line, fontsize=size, va="center_baseline",
                        color="white" if j == 0 else INK, fontweight="bold" if j == 0 else "normal")
            if j:
                ax.annotate("", (x + 0.01, mid), (x - gap_x - 0.01, mid),
                            arrowprops=dict(arrowstyle="-|>,head_width=0.11,head_length=0.16", color=INK_2,
                                            lw=0.8, shrinkA=0, shrinkB=0))
        ax.text(xs[0] + 0.40, mid, str(i + 1), fontsize=13, fontweight="bold", color="white",
                ha="center", va="center_baseline")
        if i < len(rows) - 1:
            xc = xs[0] + widths[0] / 2
            ax.annotate("", (xc, y + h + gap_y), (xc, y + h),
                        arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.2", color=NAVY,
                                        lw=1.4, shrinkA=0, shrinkB=0))
        y += h + gap_y
    save(fig, out, "Figure_1_study_procedure")
    return height


# ---------------------------------------------------------------- Figures 2 and 3

def layout_rows(sites, key):
    """Rows from top to bottom: a heading for each state, then its sites from highest to lowest rank."""
    rows, y = [], 0.0
    for code, label in STATES:
        group = sorted((s for s in sites if s["state"] == code), key=lambda s: -float(s[key]))
        if not group:
            continue
        rows.append(("head", y, label))
        y += 1
        for s in group:
            rows.append(("site", y, s))
            y += 1
        y += 0.35
    return rows, y


def rank_axes(fig, height, left, right, top, bottom, ymax):
    ax = fig.add_axes([left / WIDTH_CM, bottom / height, (right - left) / WIDTH_CM,
                       (height - top - bottom) / height])
    ax.set_xlim(0, 100)
    ax.set_ylim(ymax, -0.6)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_yticks([])
    ax.tick_params(axis="x", length=2.5, width=0.6, labelsize=9)
    for side in ("left", "right", "top"):
        ax.spines[side].set_visible(False)
    return ax


def label_rows(ax, rows, left):
    """Site names, right aligned next to the plot; state names in bold at the left edge."""
    to_axes = ax.get_yaxis_transform()
    x_left = -(left - 0.05) / (ax.get_position().width * WIDTH_CM)
    x_name = -0.30 / (ax.get_position().width * WIDTH_CM)
    for kind, y, item in rows:
        if kind == "head":
            ax.text(x_left, y, item, transform=to_axes, fontsize=9, fontweight="bold", va="center_baseline")
        else:
            ax.text(x_name, y, DISPLAY_NAME.get(item["site"], item["site"]), transform=to_axes, fontsize=9,
                    ha="right", va="center_baseline")
    return x_left, x_name


def guides(ax, ymax):
    for x in (0, 25, 75, 100):
        ax.plot([x, x], [-0.6, ymax], color=GRID, lw=0.6, zorder=0, clip_on=False)
    ax.plot([50, 50], [-0.6, ymax], color=INK_2, lw=1.1, ls=(0, (4, 2.6)), zorder=1)
    ax.text(50, -0.75, "50 = middle of the neighbours", fontsize=8, color=INK_2, ha="center", va="bottom")


AXIS_LABEL = "Percentile rank within own industrial neighbours (0 = lowest, 100 = highest)"


def figure_3(d, out):
    rows, y_end = layout_rows(d["sites"], "rank_sum26_pct")
    split = y_end + 0.05
    y_mean = split + 0.90
    ymax = y_mean + 1.75
    left, right, top, bottom = 4.55, 13.0, 1.15, 1.10
    height = top + bottom + (ymax + 0.6) * 0.50
    fig = plt.figure(figsize=(WIDTH_CM * CM, height * CM))
    ax = rank_axes(fig, height, left, right, top, bottom, ymax)
    guides(ax, ymax)
    x_left, x_name = label_rows(ax, rows, left)
    to_axes = ax.get_yaxis_transform()
    x_col = 1 + 2.15 / (right - left)

    for kind, y, s in rows:
        if kind != "site":
            continue
        r = float(s["rank_sum26_pct"])
        ax.plot([50, r], [y, y], color=BLUE, lw=1.8, alpha=0.45, solid_capstyle="butt", zorder=2)
        ax.plot(r, y, "o", ms=6.5, mfc=BLUE, mec="white", mew=0.8, zorder=3, clip_on=False)
        diff = float(s["diff_sum26_pp"])
        ax.text(x_col, y, f"{diff:+.1f}".replace("-", "\u2212"), transform=to_axes, fontsize=9, ha="right",
                va="center_baseline")
    for k, line in enumerate(("(percentage points)", "neighbours\u2019 median", "Difference from")):
        ax.text(1 + 1.70 / (right - left), -0.98 - 0.66 * k, line, transform=to_axes, fontsize=8, color=INK_2,
                ha="center", va="center_baseline")

    # Overall mean, kept apart from the site rows
    ax.plot([x_left, 1 + 3.0 / (right - left)], [split, split], transform=to_axes, color=RULE, lw=0.7, clip_on=False)
    lo, hi = d["chance"]
    ax.add_patch(Rectangle((lo, y_mean - 0.30), hi - lo, 0.60, facecolor=BAND, edgecolor="none", zorder=0.5))
    ax.plot(d["mean_rank"], y_mean, "D", ms=6.8, mfc=NAVY, mec="white", mew=0.8, zorder=4)
    ax.text(d["mean_rank"] + 2.6, y_mean, f"{d['mean_rank']:.1f}", fontsize=9, fontweight="bold",
            va="center_baseline", bbox=dict(facecolor="white", edgecolor="none", pad=0.6), zorder=3)
    ax.text(x_name, y_mean, f"Mean rank, all {d['n_sites']} sites", transform=to_axes, fontsize=9,
            fontweight="bold", ha="right", va="center_baseline")
    for k, line in enumerate(("Shaded: 95% range expected", f"by chance, {lo:.1f} to {hi:.1f}")):
        ax.text(x_name, y_mean + 0.80 + 0.66 * k, line, transform=to_axes, fontsize=8, color=INK_2,
                ha="right", va="center_baseline")
    fig.text((left + right) / 2 / WIDTH_CM, 0.16 / height, AXIS_LABEL, fontsize=9, ha="center", va="bottom")
    save(fig, out, "Figure_3_green_cover_by_site")
    return height


def figure_5(d, out):
    rows, y_end = layout_rows(d["canopy"], "rank_sum26_pct")
    split = y_end + 0.05
    y_mean = split + 1.25
    ymax = y_mean + 0.75
    left, right, top, bottom = 4.45, 15.55, 1.20, 1.10
    height = top + bottom + (ymax + 0.6) * 0.53
    fig = plt.figure(figsize=(WIDTH_CM * CM, height * CM))
    ax = rank_axes(fig, height, left, right, top, bottom, ymax)
    guides(ax, ymax)
    x_left, x_name = label_rows(ax, rows, left)
    to_axes = ax.get_yaxis_transform()

    green = dict(marker="o", ms=7.0, mfc=BLUE, mec="white", mew=0.8, ls="none")
    tree = dict(marker="D", ms=5.8, mfc="white", mec=ORANGE, mew=1.6, ls="none")

    def pair(y, g, c):
        ax.plot([g, c], [y, y], color="#a6a6a6", lw=1.2, zorder=2, solid_capstyle="butt")
        ax.plot(g, y, zorder=4, clip_on=False, **green)
        ax.plot(c, y, zorder=3, clip_on=False, **tree)

    for kind, y, s in rows:
        if kind == "site":
            pair(y, float(s["rank_sum26_pct"]), float(s["rank_woody_pct"]))

    ax.plot([x_left, 1], [split, split], transform=to_axes, color=RULE, lw=0.7, clip_on=False)
    g, c = d["mean_green_canopy_sites"], d["mean_canopy"]
    pair(y_mean, g, c)
    for x in (g, c):
        ax.text(x, y_mean - 0.68, f"{x:.1f}", fontsize=9, fontweight="bold", ha="center", va="center_baseline",
                bbox=dict(facecolor="white", edgecolor="none", pad=0.4), zorder=1.5)
    ax.text(x_name, y_mean, f"Mean rank, {len(d['canopy'])} sites", transform=to_axes, fontsize=9,
            fontweight="bold", ha="right", va="center_baseline")

    handles = [ax.plot([], [], **green)[0], ax.plot([], [], **tree)[0]]
    fig.legend(handles, ["Green cover (Sentinel-2, summer 2025\u201326)",
                         "Tree canopy above 3 m (open government maps)"],
               loc="upper center", bbox_to_anchor=(0.5, 1 - 0.02 / height), ncol=2, frameon=False,
               fontsize=9, handletextpad=0.3, columnspacing=2.0, borderaxespad=0.1)
    fig.text((left + right) / 2 / WIDTH_CM, 0.16 / height, AXIS_LABEL, fontsize=9, ha="center", va="bottom")
    save(fig, out, "Figure_5_green_cover_and_tree_canopy")
    return height


# ---------------------------------------------------------------- image figures

COPPER = "#d7263d"   # property outline on images
GREENS = plt.get_cmap("YlGn").copy()
GREENS.set_bad("#d9d9d9")
SIDE = 600.0         # side of the saved satellite windows in metres


def images():
    z = np.load(RES / "image_examples.npz")
    out = {}
    for key in z.files:
        name, field = key.split("|")
        out.setdefault(name, {})[field] = z[key]
    return out


def natural(rgb):
    """Brighten surface reflectance for display; places without a clear image are grey."""
    shown = np.clip(rgb / 0.40, 0, 1) ** (1 / 1.7)
    return np.where(np.isfinite(rgb), shown, 0.85)


def panel(fig, x, y, size, height, view):
    """Square axes placed in centimetres from the top left, showing `view` metres around the property."""
    ax = fig.add_axes([x * CM / fig.get_figwidth(), 1 - (y + size) / height,
                       size * CM / fig.get_figwidth(), size / height])
    lo, hi = (SIDE - view) / 2, (SIDE + view) / 2
    ax.set_xticks([]), ax.set_yticks([])
    for s in ax.spines.values():
        s.set_linewidth(0.5), s.set_color(RULE)
    return ax, lambda: (ax.set_xlim(lo, hi), ax.set_ylim(-hi, -lo))


def sat(ax, im, kind, lw=1.4):
    e, o = (0, SIDE, -SIDE, 0), im["outline"]
    if kind == "natural":
        ax.imshow(natural(im["rgb"]), extent=e, interpolation="nearest")
    else:
        ax.imshow(np.clip(im["fv"], 0, 100), extent=e, interpolation="nearest", cmap=GREENS, vmin=0, vmax=100)
    ax.plot(o[:, 0], o[:, 1], color=COPPER, lw=lw, solid_joinstyle="miter")


def scale_bar(ax, view, metres=100, color="white", size=8):
    lo = (SIDE - view) / 2
    x, y = lo + 0.05 * view, -(lo + 0.94 * view)
    ax.plot([x, x + metres], [y, y], color="black", lw=3.4, solid_capstyle="butt", zorder=5)
    ax.plot([x, x + metres], [y, y], color=color, lw=1.9, solid_capstyle="butt", zorder=6)
    t = ax.text(x + metres / 2, y + 0.025 * view, f"{metres} m", ha="center", va="bottom", fontsize=size, color=color, zorder=6)
    t.set_path_effects([patheffects.withStroke(linewidth=1.6, foreground="black")])


def green_bar(fig, x, y, w, height, label):
    fw = fig.get_figwidth()
    ax = fig.add_axes([x * CM / fw, 1 - (y + 0.28) / height, w * CM / fw, 0.28 / height])
    ax.imshow(np.linspace(0, 1, 256)[None], aspect="auto", cmap=GREENS, extent=(0, 100, 0, 1))
    ax.set_yticks([]), ax.set_xticks([0, 25, 50, 75, 100]), ax.tick_params(length=2, width=0.5, labelsize=8, pad=1.5)
    for s in ax.spines.values():
        s.set_linewidth(0.5), s.set_color(RULE)
    fig.text((x - 0.2) * CM / fw, 1 - (y + 0.14) / height, label, fontsize=9, ha="right", va="center")


def pct(v):
    return f"{float(v):.1f}%"


def figure_2(d, out):
    im = images()
    size, gap, top, view = 3.82, 0.24, 1.05, 300
    height = top + 2 * (0.62 + size) + 0.25 + 1.0
    fig = plt.figure(figsize=(WIDTH_CM * CM, height * CM))
    heads = ("(a) Infrared aerial\nimage, 2019", "(b) Sentinel-2 image,\nsummer 2025\u201326", "(c) Green cover of\neach 10 m pixel", "(d) Tree canopy\nmap, 2021")
    for k, h in enumerate(heads):
        fig.text((k * (size + gap) + size / 2) / WIDTH_CM, 1 - 0.08 / height, h, fontsize=9, ha="center", va="top", linespacing=1.1)
    for row, (name, title) in enumerate((("Equinix ME1/ME2", "Data centre (Equinix ME1/ME2)"), ("NEIGHBOUR", "Typical industrial neighbour"))):
        i, y = im[name], top + row * (size + 0.62)
        fig.text(0, 1 - (y + 0.32) / height, title, fontsize=9.5, fontweight="bold", va="center")
        fig.text(1, 1 - (y + 0.32) / height, f"Green cover {pct(i['green'])}   Tree canopy {pct(i['canopy'])}", fontsize=9.5, ha="right", va="center")
        y += 0.56
        o, t, c = i["outline_mga"], i["trees"], i["cir"]
        half = c.shape[0] * 0.25 / 2
        e = (SIDE / 2 - half, SIDE / 2 + half, -SIDE / 2 - half, -SIDE / 2 + half)
        for k in range(4):
            ax, fit = panel(fig, k * (size + gap), y, size, height, view)
            if k == 0:
                ax.imshow(c, extent=e, interpolation="antialiased")
                ax.plot(o[:, 0], o[:, 1], color="#ffd400", lw=1.6)
            elif k == 3:
                grey = c.mean(-1)
                ax.imshow(200 + 55 * grey / 255, extent=e, cmap="gray", vmin=0, vmax=255, interpolation="antialiased")
                cuts = np.flatnonzero(np.isnan(t[:, 0]))
                for a, b in zip(np.r_[0, cuts[:-1] + 1], cuts):
                    ax.fill(t[a:b, 0], t[a:b, 1], facecolor="#1b7837", edgecolor="none")
                ax.plot(o[:, 0], o[:, 1], color=COPPER, lw=1.4)
            else:
                sat(ax, i, "natural" if k == 1 else "green")
            fit()
            if k == 0 and row == 0:
                scale_bar(ax, view)
    green_bar(fig, 2 * (size + gap) + 0.1, height - 0.95, 3.6, height, "Green cover (%)")
    save(fig, out, "Figure_2_from_image_to_measurement")
    return height


def figure_4(d, out):
    im = images()
    by = {s["site"]: s for s in d["sites"]}
    rank = lambda s: float(by[s]["rank_sum26_pct"])
    canopy_rank = lambda s: float(by[s]["rank_woody_pct"])
    low = min(by, key=rank)
    middle = min(by, key=lambda s: abs(rank(s) - 50))
    grassy = max((s["site"] for s in d["canopy"]), key=lambda s: rank(s) - canopy_rank(s))
    top_site = max(by, key=lambda s: (rank(s), float(by[s]["dc_fv_sum26_pct"])))
    chosen = [(low, "Lowest rank"), (middle, "Closest to the middle"), (grassy, "Green, but few trees"), (top_site, "Highest rank")]
    size, gap, top, view = 3.82, 0.24, 1.45, 340
    height = top + 2 * size + 0.2 + 1.55 + 0.95
    fig = plt.figure(figsize=(WIDTH_CM * CM, height * CM))
    for k, (name, what) in enumerate(chosen):
        x, s = k * (size + gap), by[name]
        assert abs(float(im[name]["green"]) - float(s["dc_fv_sum26_pct"])) < 0.01
        mid = (x + size / 2) / WIDTH_CM
        fig.text(mid, 1 - 0.30 / height, what, fontsize=9.5, fontweight="bold", ha="center", va="center")
        fig.text(mid, 1 - 0.74 / height, DISPLAY_NAME.get(name, name), fontsize=9, ha="center", va="center")
        fig.text(mid, 1 - 1.15 / height, f"Rank {rank(name):.0f} of 100", fontsize=9, ha="center", va="center")
        for r, kind in enumerate(("natural", "green")):
            ax, fit = panel(fig, x, top + r * (size + 0.2), size, height, view)
            sat(ax, im[name], kind)
            fit()
            if k == 0 and r == 0:
                scale_bar(ax, view)
        y = top + 2 * size + 0.2
        fig.text(mid, 1 - (y + 0.30) / height, f"Green cover {pct(s['dc_fv_sum26_pct'])}", fontsize=9, ha="center", va="center")
        fig.text(mid, 1 - (y + 0.70) / height, f"Neighbours\u2019 median {pct(s['comp_med_fv_sum26_pct'])}", fontsize=9, ha="center", va="center", color=INK_2)
        tree = f"Tree canopy rank {canopy_rank(name):.0f}" if s["rank_woody_pct"] != "" else "No canopy map"
        fig.text(mid, 1 - (y + 1.10) / height, tree, fontsize=9, ha="center", va="center", color=INK_2)
    green_bar(fig, 7.3, height - 0.90, 5.0, height, "Green cover of each 10 m pixel (%)")
    print("   Figure 4 sites:", [(n, round(rank(n), 1)) for n, _ in chosen])
    save(fig, out, "Figure_4_what_the_ranks_look_like")
    return height


def figure_s1(d, out):
    im = images()
    width, size, gap, view = 24.0, 2.30, 0.10, 440
    order = [[s for s in d["sites"] if s["state"] == "VIC"] + [s for s in d["sites"] if s["state"] == "ACT"],
             [s for s in d["sites"] if s["state"] == "NSW"]]
    band = 1.0 + 2 * size + gap
    height = 2 * band + 0.25 + 1.0
    fig = plt.figure(figsize=(width * CM, height * CM))
    for b, sites in enumerate(order):
        sites = sorted(sites, key=lambda s: ("VIC ACT NSW".index(s["state"]), -float(s["rank_sum26_pct"])))
        for k, s in enumerate(sites):
            x, y, name = k * (size + gap), b * (band + 0.25), s["site"]
            mid = (x + size / 2) / width
            fig.text(mid, 1 - (y + 0.22) / height, DISPLAY_NAME.get(name, name).replace("Digital Realty", "Digital R."). replace("Dataspace Noble Park North", "Dataspace Noble Pk"), fontsize=7, fontweight="bold", ha="center", va="center")
            fig.text(mid, 1 - (y + 0.52) / height, f"Green cover {pct(s['dc_fv_sum26_pct'])}", fontsize=7, ha="center", va="center")
            fig.text(mid, 1 - (y + 0.81) / height, f"{s['state']}, rank {float(s['rank_sum26_pct']):.0f}", fontsize=7, ha="center", va="center", color=INK_2)
            for r, kind in enumerate(("natural", "green")):
                ax, fit = panel(fig, x, y + 1.0 + r * (size + gap), size, height, view)
                sat(ax, im[name], kind, lw=0.9)
                fit()
                if k == 0 and r == 0 and b == 0:
                    scale_bar(ax, view, size=7)
    green_bar(fig, 11.5, height - 0.85, 5.5, height, "Green cover of each 10 m pixel (%)")
    save(fig, out, "Figure_S1_images_of_all_19_data_centres")
    return height


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    out = ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    d = load()
    print("font:", set_style())
    print(f"sites {d['n_sites']} {d['by_state']}; mean rank {d['mean_rank']:.1f}, chance {d['chance']}")
    print(f"neighbours: {d['n_eligible']:,} eligible, {d['n_used']:,} with enough clear images in summer 2025-26")
    print(f"canopy sites {len(d['canopy'])}: green {d['mean_green_canopy_sites']:.1f}, canopy {d['mean_canopy']:.1f}")
    print(f"error (RMSE): {d['rmse']}; audit parcels {d['n_audit']}; draws {d['draws']:,}")
    for name, fn in (("Figure 1", figure_1), ("Figure 2", figure_2), ("Figure 3", figure_3), ("Figure 4", figure_4),
                     ("Figure 5", figure_5), ("Figure S1", figure_s1)):
        print(f"{name}: {24 if name == 'Figure S1' else WIDTH_CM:.0f} x {fn(d, out):.1f} cm")


if __name__ == "__main__":
    main()
