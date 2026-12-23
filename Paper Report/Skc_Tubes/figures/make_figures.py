"""Generate column-width IEEE figures for the G10 report.

All numbers are copied from the outputs of G10_Autoencoder_Full.ipynb
(seed 42, official testing set, 82,332 rows). Re-run this script if the
notebook is re-executed and its numbers change.

    python make_figures.py      # writes the PDFs next to this file
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent
DT_C, AE_C = "#257de0", "#eb6311"   # validated categorical slots 1-2
INK, MUTED, GRID = "#1a1a1a", "#5c5c5c", "#e7e7e7"

plt.rcParams.update({
    "font.family": "serif", "font.size": 7.5, "axes.titlesize": 8,
    "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 7, "axes.edgecolor": "#c2c2c2", "axes.linewidth": 0.6,
    "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK,
    "axes.labelcolor": INK, "pdf.fonttype": 42,
})

# ------------------------------------------------------------------ Fig. 1
# Confusion matrices [[TN, FP], [FN, TP]] (notebook cell 50 / evaluation_results.json)
cms = {
    "Decision Tree": np.array([[28253, 8747], [1667, 43665]]),
    "Autoencoder (Opt-F1 thr.)": np.array([[26269, 10731], [5735, 39597]]),
}
fig, axes = plt.subplots(1, 2, figsize=(3.5, 1.75))
for ax, (name, cm) in zip(axes, cms.items()):
    row_pct = cm / cm.sum(axis=1, keepdims=True)
    ax.imshow(row_pct, cmap="Blues", vmin=0, vmax=1.15)
    for i in range(2):
        for j in range(2):
            dark = row_pct[i, j] > 0.6
            ax.text(j, i, f"{cm[i, j]:,}\n({row_pct[i, j]:.1%})", ha="center", va="center",
                    fontsize=6.8, color="white" if dark else INK)
    ax.set_xticks([0, 1], ["Normal", "Attack"])
    ax.set_yticks([0, 1], ["Normal", "Attack"])
    ax.set_xlabel("Predicted")
    ax.set_title(name)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
axes[0].set_ylabel("Actual")
axes[1].set_yticklabels([])
fig.tight_layout(w_pad=0.6)
fig.savefig(OUT / "cm_taskA.pdf", bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------------------ Fig. 2
# Detection rate per attack category on the test set (notebook cell 54)
cats = ["Generic", "Exploits*", "Fuzzers", "DoS", "Reconnaissance",
        "Analysis", "Backdoor", "Shellcode", "Worms"]
n_test = [18871, 11132, 6062, 4089, 3496, 677, 583, 378, 44]
dt_rec = [99.83, 96.10, 82.04, 98.73, 99.60, 95.27, 99.66, 97.88, 93.18]
ae_rec = [99.42, 91.86, 60.10, 94.77, 48.03, 100.00, 96.05, 35.98, 88.64]
order = np.argsort(ae_rec)                      # worst AE category at the bottom
y = np.arange(len(cats))
h = 0.36
fig, ax = plt.subplots(figsize=(3.5, 2.6))
for k, idx in enumerate(order):
    ax.barh(k + h / 2 + 0.02, dt_rec[idx], height=h, color=DT_C, label="Decision Tree" if k == 0 else None)
    ax.barh(k - h / 2 - 0.02, ae_rec[idx], height=h, color=AE_C, label="Autoencoder (Opt-F1)" if k == 0 else None)
    ax.text(ae_rec[idx] + 1, k - h / 2 - 0.02, f"{ae_rec[idx]:.0f}", va="center", fontsize=6, color=MUTED)
ax.set_yticks(y, [f"{cats[i]} (n={n_test[i]:,})" for i in order])
ax.set_xlim(0, 108)
ax.set_xlabel("Detection rate on test set (%)")
ax.xaxis.grid(True, color=GRID, linewidth=0.5)
ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.legend(loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=2, frameon=False)
fig.tight_layout()
fig.savefig(OUT / "per_category.pdf", bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------------------ Fig. 3
# Top-10 features (notebook cell 63)
dt_top = [("sttl", 0.701030), ("sbytes", 0.041789), ("ct_state_ttl", 0.039434),
          ("ct_dst_src_ltm", 0.036466), ("synack", 0.033662), ("smean", 0.024397),
          ("dmean", 0.020461), ("ct_srv_src", 0.014857), ("sloss", 0.013566),
          ("ct_srv_dst", 0.012846)]
ae_top = [("sttl", 0.174525), ("swin", 0.088762), ("ct_state_ttl", 0.079349),
          ("dmean", 0.076857), ("sloss", 0.076134), ("state", 0.066910),
          ("dwin", 0.066438), ("service", 0.066438), ("spkts", 0.064333),
          ("trans_depth", 0.063128)]
shared = {"sttl", "ct_state_ttl", "dmean", "sloss"}

fig, axes = plt.subplots(1, 2, figsize=(3.5, 2.2))
panels = [(axes[0], dt_top, DT_C, "Decision Tree", "Gini importance"),
          (axes[1], ae_top, AE_C, "Autoencoder", "ROC-AUC drop (perm.)")]
for ax, data, color, title, xlabel in panels:
    names = [n for n, _ in data][::-1]
    vals = [v for _, v in data][::-1]
    ax.barh(range(10), vals, height=0.62, color=color)
    ax.set_yticks(range(10), names)
    for lbl in ax.get_yticklabels():
        if lbl.get_text() in shared:
            lbl.set_fontweight("bold")
            lbl.set_color(INK)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.xaxis.grid(True, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, max(vals) * 1.08)
fig.tight_layout(w_pad=0.8)
fig.savefig(OUT / "top10_features.pdf", bbox_inches="tight")
plt.close(fig)

print("Wrote:", *(p.name for p in sorted(OUT.glob("*.pdf"))))
