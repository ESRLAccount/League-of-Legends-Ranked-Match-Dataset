
import os
import pandas as pd
from collections import Counter
import time

start_time = time.time()


main_file          = "../3_Filter_1/MasterFile_Match_Resume_with_Assigned_Ranks_and_Team_Averages_Filled.csv"
composition_folder = "../4_Filter_1_RankWise_ALL_Compositions_WinLoss"
output_folder      = "../4_Filter_2_Composition_With_Average_Scores"
os.makedirs(output_folder, exist_ok=True)

champion_types = ["Controller", "Fighter", "Mage", "Marksman", "Slayer", "Specialist", "Tank"]
champion_cols  = [f"ChampionType_{ct}" for ct in champion_types]

score_cols = [
    "Avg_CompositVisionScore",
    "Avg_PingScore",
    "Avg_Movement",
    "Avg_RotationScore",
    "Avg_SplitScore",
]

# Source column names in master file (mapped to avg col names)
src_score_map = {
    "Avg_PingScore"           : "PingScore",
    "Avg_CompositVisionScore" : "CompositVisionScore",
    "Avg_Movement"            : "movement",
    "Avg_RotationScore"       : "RotationScore",
    "Avg_SplitScore"          : "split_score",
}


# LOAD AND PREPARE MASTER DATA
print("Loading master file...")
df = pd.read_csv(main_file, low_memory=False)
df = df.reset_index(drop=True)


# --- STEP 1 — Per-match per-team score averages + composition matching ---
print("Processing composition score averages per rank...\n")

for comp_file in os.listdir(composition_folder):
    if not comp_file.endswith(".csv"):
        continue

    comp_df   = pd.read_csv(os.path.join(composition_folder, comp_file))
    rank_name = comp_file.replace("_ALL_compositions_win_loss.csv", "").upper()

    rank_df = df[df['assigned_rank'].str.upper() == rank_name].reset_index(drop=True)

    if rank_df.empty:
        print(f"No data for rank {rank_name}, skipping.")
        continue

    records = []

    for start_idx in range(0, len(rank_df) - 5, 10):
        match_df = rank_df.iloc[start_idx:start_idx + 10]

        for team_win_status in [True, False]:
            team_df = match_df[match_df['win'] == team_win_status]

            if team_df.empty or team_df['ChampionType'].isna().any():
                continue

            champ_count = Counter(team_df['ChampionType'].dropna())
            comp_counts = [champ_count.get(ct, 0) for ct in champion_types]

            for _, comp_row in comp_df.iterrows():
                if comp_counts == comp_row[champion_cols].tolist():
                    avg_scores = {
                        avg_col: pd.to_numeric(team_df[src_col], errors="coerce").mean()
                        for avg_col, src_col in src_score_map.items()
                    }
                    records.append({
                        **{col: comp_row[col] for col in champion_cols},
                        "Unique_Identifier" : comp_row["Unique_Identifier"],
                        "Result"            : "Win" if team_win_status else "Loss",
                        **avg_scores,
                    })
                    break

    if not records:
        print(f"No composition matches found for rank {rank_name}, skipping.")
        continue


    # --- STEP 2 — Avg-of-averages + Win/Loss counts ---

    results_df = pd.DataFrame(records)

    identifier_cols = [col for col in results_df.columns
                       if col not in score_cols + ["Result"]]

    # Win / Loss counts per composition
    counts = (
        results_df.groupby(identifier_cols + ["Result"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )
    # Normalise column names to Win / Lose
    counts = counts.rename(columns={"Loss": "Lose", "Win": "Win"})
    for col in ["Win", "Lose"]:
        if col not in counts.columns:
            counts[col] = 0

    # Avg-of-averages per composition per Result
    grouped = (
        results_df.groupby(identifier_cols + ["Result"])[score_cols]
        .mean()
        .reset_index()
    )

    # Pivot to wide format: one row per composition
    pivot_mean = grouped.pivot(index=identifier_cols, columns="Result", values=score_cols)
    pivot_mean.columns = [
        f"{col}_{res if res != 'Loss' else 'Lose'}"
        for col, res in pivot_mean.columns
    ]
    pivot_mean = pivot_mean.reset_index()

    # Merge counts and pivoted averages
    result_df = counts.merge(pivot_mean, on=identifier_cols, how="outer")

    # Build final column order
    ordered_cols = identifier_cols + ["Win", "Lose"]
    for col in score_cols:
        for suffix in ["Win", "Lose"]:
            full_col = f"{col}_{suffix}"
            if full_col in result_df.columns:
                ordered_cols.append(full_col)

    result_df = result_df[[c for c in ordered_cols if c in result_df.columns]]

    # Sort by Wins descending
    result_df = result_df.sort_values("Win", ascending=False).reset_index(drop=True)

    output_path = os.path.join(output_folder, f"{rank_name}_composition_score_averages.csv")
    result_df.to_csv(output_path, index=False, float_format="%.5f")
    print(f"Saved: {output_path}")

print("\nAll ranks processed.")
print(f"Total time: {time.time() - start_time:.2f} seconds")
