import matplotlib
matplotlib.use("Agg")

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import gaussian_kde
from matplotlib.colors import TwoSlopeNorm
import importlib
importlib.invalidate_caches()

def to_bool_series(s):
    if s.dtype == bool:
        return s
    def f(v):
        if isinstance(v, (bool, np.bool_)): return bool(v)
        if pd.isna(v): return False
        return str(v).strip().lower() in ("true","t","1","yes","y")
    return s.map(f)

def find_rank_file(folder, rank):
    rank_l = rank.lower()
    for fname in sorted(os.listdir(folder)):
        if fname.lower().endswith(".csv") and rank_l in fname.lower():
            return os.path.join(folder, fname)
    return None

def common_grid(xmin, xmax, ymin, ymax, n=300):
    xx, yy = np.meshgrid(np.linspace(xmin, xmax, n),
                         np.linspace(ymin, ymax, n))
    return xx, yy

def kde_grid(x, y, xx, yy):
    x = pd.to_numeric(x, errors="coerce").dropna().to_numpy(dtype=float)
    y = pd.to_numeric(y, errors="coerce").dropna().to_numpy(dtype=float)
    if len(x) < 5 or len(y) < 5:
        return None
    pts = np.vstack([x, y])
    kde = gaussian_kde(pts)
    z = kde(np.vstack([xx.ravel(), yy.ravel()])).reshape(xx.shape)
    if z.max() > 0:
        z = z / z.max()
    if np.allclose(z, 0, atol=1e-6) or (z.max() - z.min()) < 1e-3:
        return None
    return np.array(z, dtype=float)

# ---------- abbreviation decoder ----------
abbr_map = {
    "Ct": "Controller", "Ft": "Fighter", "Mg": "Mage",
    "Mn": "Marksman",   "Sr": "Slayer",  "St": "Specialist", "Tk": "Tank"
}

def expand_code(code):
    parts = [abbr_map.get(code[i:i+2], code[i:i+2]) for i in range(0, len(code), 2)]
    return "_".join(parts)

# ---------- rank pairs (RankA=Green, RankB=Purple) ----------
RANK_PAIRS = [
    ("Challenger",  "Gold"),
    ("Master",      "Emerald"),
    ("Grandmaster", "Platinum"),
]

ALL_RANKS = list({t for pair in RANK_PAIRS for t in pair})

# ---------- chunked loader ----------
def load_needed_data(match_data_path, chunksize=200_000):
    """
    Read the CSV in chunks, keeping only the 9 needed columns
    and only rows belonging to ranks we actually use.
    """
    needed_cols = [
        "match_id", "participantId", "individualPosition",
        "assigned_rank", "Unique_Identifier",
        "position_x", "position_y",
        "time", "win_single_value"
    ]

    # Detect available columns from header only
    header = pd.read_csv(match_data_path, nrows=0)
    load_cols = [c for c in needed_cols if c in header.columns]
    missing   = [c for c in needed_cols if c not in header.columns]
    if missing:
        print(f"Columns not found in file (skipped): {missing}")

    ranks_lower = {t.lower() for t in ALL_RANKS}

    chunks = []
    total  = 0
    print(f"Reading file in chunks ({chunksize:,} rows each)...")
    for chunk in pd.read_csv(match_data_path, usecols=load_cols,
                             chunksize=chunksize, low_memory=False):
        # Keep only participantId 1-5 AND relevant ranks
        chunk = chunk[chunk["participantId"].between(1, 5)]
        if "assigned_rank" in chunk.columns:
            chunk = chunk[
                chunk["assigned_rank"].astype(str).str.lower().isin(ranks_lower)
            ]
        chunks.append(chunk)
        total += len(chunk)
        print(f"  ✔ Kept {total:,} rows so far...")

    df = pd.concat(chunks, ignore_index=True)
    print(f"Loaded {len(df):,} rows total.")
    return df, load_cols

# ---------- main ----------
def generate_heatmaps(
    match_data_path: str,
    rank_folder_path: str,
    output_folder: str,
    grid_bins: int = 300
):
    print("Current working directory:", os.getcwd())
    output_folder = os.path.abspath(output_folder)
    os.makedirs(output_folder, exist_ok=True)
    print("Figures will be saved into:", output_folder)

    df, _ = load_needed_data(match_data_path)
    df["win_single_value"] = to_bool_series(df["win_single_value"])

    xmin, xmax = float(df["position_x"].min()), float(df["position_x"].max())
    ymin, ymax = float(df["position_y"].min()), float(df["position_y"].max())
    xx, yy = common_grid(xmin, xmax, ymin, ymax, n=grid_bins)

    for pos in ["JUNGLE", "UTILITY"]:
        print(f"\n=== Processing {pos} ===")

        for rank_a, rank_b in RANK_PAIRS:
            print(f"  -- Pair: {rank_a} vs {rank_b} --")

            file_a = find_rank_file(rank_folder_path, rank_a)
            if file_a is None:
                print(f"  No file for {rank_a}, skipping pair.")
                continue

            rank_a_df = pd.read_csv(file_a)
            top_ids = (
                rank_a_df.sort_values("Win", ascending=False)["Unique_Identifier"]
                .dropna().astype(str).head(3).tolist()
            )

            slice_a = df[
                (df["assigned_rank"].astype(str).str.lower() == rank_a.lower()) &
                (df["individualPosition"] == pos)
            ]
            slice_b = df[
                (df["assigned_rank"].astype(str).str.lower() == rank_b.lower()) &
                (df["individualPosition"] == pos)
            ]

            if slice_a.empty and slice_b.empty:
                print(f"  No data for either rank in {pos}, skipping.")
                continue

            for idx, uid in enumerate(top_ids, start=1):
                uid_a = slice_a[slice_a["Unique_Identifier"].astype(str) == uid]
                uid_b = slice_b[slice_b["Unique_Identifier"].astype(str) == uid]

                matches_a = uid_a["match_id"].drop_duplicates()
                matches_b = uid_b["match_id"].drop_duplicates()
                target = min(len(matches_a), len(matches_b))

                if target > 0:
                    sampled_a_ids = matches_a.sample(target, random_state=42)
                    sampled_b_ids = matches_b.sample(target, random_state=42)
                    uid_a = uid_a[uid_a["match_id"].isin(sampled_a_ids)]
                    uid_b = uid_b[uid_b["match_id"].isin(sampled_b_ids)]

                phases = {
                    "Early": (
                        uid_a[uid_a["time"] <= 10],
                        uid_b[uid_b["time"] <= 10],
                    ),
                    "Mid": (
                        uid_a[(uid_a["time"] >= 11) & (uid_a["time"] <= 20)],
                        uid_b[(uid_b["time"] >= 11) & (uid_b["time"] <= 20)],
                    ),
                    "Late": (
                        uid_a[uid_a["time"] >= 21],
                        uid_b[uid_b["time"] >= 21],
                    ),
                }

                fig, axes = plt.subplots(3, 3, figsize=(16, 16))
                expanded  = expand_code(uid)
                fig.suptitle(
                    f"{rank_a} vs {rank_b} — {uid} (UID{idx}) [{pos} Heatmaps]\n({expanded})",
                    fontsize=24, weight="bold"
                )

                total_a = uid_a["match_id"].nunique()
                total_b = uid_b["match_id"].nunique()
                fig.text(
                    0.01, 0.94,
                    f"{rank_a} matches: {total_a}\n"
                    f"{rank_b} matches: {total_b}",
                    ha="left", va="top", fontsize=14, weight="bold"
                )

                for r, (phase_name, (ph_a, ph_b)) in enumerate(phases.items()):
                    ax1, ax2, ax3 = axes[r, 0], axes[r, 1], axes[r, 2]

                    zA = kde_grid(ph_a["position_x"], ph_a["position_y"], xx, yy)
                    zB = kde_grid(ph_b["position_x"], ph_b["position_y"], xx, yy)

                    # RankA — Green
                    if zA is not None:
                        c1 = ax1.contourf(xx, yy, zA, levels=15, cmap="Greens", alpha=0.8)
                        fig.colorbar(c1, ax=ax1)
                        ax1.scatter(ph_a["position_x"], ph_a["position_y"],
                                    s=1, c="black", alpha=0.3)
                    else:
                        ax1.set_facecolor("white")
                    ax1.set_title(f"{phase_name} — {rank_a}", fontsize=18)

                    # RankB — Purple
                    if zB is not None:
                        c2 = ax2.contourf(xx, yy, zB, levels=15, cmap="Purples", alpha=0.8)
                        fig.colorbar(c2, ax=ax2)
                        ax2.scatter(ph_b["position_x"], ph_b["position_y"],
                                    s=1, c="black", alpha=0.3)
                    else:
                        ax2.set_facecolor("white")
                    ax2.set_title(f"{phase_name} — {rank_b}", fontsize=18)

                    # Difference: RankA − RankB
                    if (zA is not None) or (zB is not None):
                        zA_safe      = zA if zA is not None else np.zeros_like(xx)
                        zB_safe      = zB if zB is not None else np.zeros_like(xx)
                        diffZ        = zA_safe - zB_safe
                        norm         = TwoSlopeNorm(vcenter=0, vmin=-0.64, vmax=0.64)
                        fixed_levels = np.linspace(-0.64, 0.64, 17)

                        c3 = ax3.contourf(xx, yy, diffZ, levels=fixed_levels,
                                          cmap="PRGn", norm=norm, alpha=0.8)
                        ax3.contour(xx, yy, diffZ, levels=fixed_levels,
                                    colors="black", linewidths=0.4, norm=norm)
                        cbar = fig.colorbar(c3, ax=ax3)
                        cbar.set_ticks(np.linspace(-0.64, 0.64, 9))
                    else:
                        ax3.set_facecolor("white")
                    ax3.set_title(f"{phase_name} — Diff ({rank_a}−{rank_b})", fontsize=18)

                # --- tick formatting ---
                for ax in axes.flat:
                    ax.set_xticks([2000, 6000, 10000, 14000])
                    ax.set_yticks([2000, 6000, 10000, 14000])
                    ax.set_xticklabels(["2000", "6000", "10000", "14000"],
                                       fontsize=10, fontweight="bold")
                    ax.set_yticklabels(["2000", "6000", "10000", "14000"],
                                       fontsize=10, fontweight="bold")

                for cb_ax in fig.axes:
                    if cb_ax not in list(axes.flat):
                        for label in cb_ax.yaxis.get_ticklabels():
                            label.set_fontweight("bold")
                            label.set_fontsize(10)


                plt.tight_layout(rect=[0, 0, 1, 0.96])

                pair_label = f"{rank_a}_vs_{rank_b}"
                out_png = os.path.join(
                    output_folder,
                    f"{pair_label}_{uid}_UID{idx}_{pos}_heatmaps.png"
                )
                plt.savefig(out_png, dpi=300)
                plt.close(fig)
                print(f"  Saved: {out_png}")

    print("\nALL DONE.")


generate_heatmaps(
    match_data_path  = "../../6_Join/Masterfile_MatchTimeline_Enriched_With_Ranks_UID_and_Average_Scores.csv",
    rank_folder_path = "../../4_Filter_1_RankWise_ALL_Compositions_WinLoss",
    output_folder    = "../../7_Heatmaps_RankComparison"
)
