
import os
import re
import pandas as pd


master_file = "../3_Filter_1/MasterFile_Match_Resume_with_Assigned_Ranks_and_Team_Averages_Filled.csv"
avg_folder  = "../4_Filter_2_Composition_With_Average_Scores"
output_file = "../3_Filter_1/MasterFile_Match_Resume_Updated_with_Rank_Level_Average_Scores_Filled.csv"

# # LOAD MASTER FILE
print("Loading master file...")
df = pd.read_csv(master_file, low_memory=False)
df = df.reset_index(drop=True)
print(f"  Loaded {len(df)} rows.")

# LOAD ALL AVG CSV FILES
print("\nLoading avg score CSV files...")

# Original column names in lookup CSVs
lookup_avg_cols = [
    "Avg_CompositVisionScore_Win",  "Avg_CompositVisionScore_Lose",
    "Avg_PingScore_Win",            "Avg_PingScore_Lose",
    "Avg_Movement_Win",             "Avg_Movement_Lose",
    "Avg_RotationScore_Win",        "Avg_RotationScore_Lose",
    "Avg_SplitScore_Win",           "Avg_SplitScore_Lose",
]

# New column names in master file (Rank_ prefix)
master_avg_cols = [f"Rank_{c}" for c in lookup_avg_cols]

all_avg_dfs = []
for fname in os.listdir(avg_folder):
    if not fname.endswith(".csv"):
        continue
    fpath = os.path.join(avg_folder, fname)
    tmp   = pd.read_csv(fpath)

    m = re.search(
        r'(iron|bronze|silver|gold|platinum|emerald|diamond|master|grandmaster|challenger)',
        fname, re.IGNORECASE
    )
    tmp["assigned_rank"] = m.group(1).upper() if m else fname.replace(".csv", "").upper()

    keep = ["Unique_Identifier", "assigned_rank"] + [c for c in lookup_avg_cols if c in tmp.columns]
    all_avg_dfs.append(tmp[keep])

lookup = pd.concat(all_avg_dfs, ignore_index=True)
lookup["assigned_rank"]     = lookup["assigned_rank"].astype(str).str.upper().str.strip()
lookup["Unique_Identifier"] = lookup["Unique_Identifier"].astype(str).str.strip()
print(f"  Lookup table built: {len(lookup)} rows across {len(all_avg_dfs)} rank files.")

# INITIALISE NEW COLUMNS IN MASTER
for col in master_avg_cols:
    df[col] = float("nan")

# Pre-cache column positions
col_positions = {col: df.columns.get_loc(col) for col in master_avg_cols}

# ASSIGN RANK BASED AVG SCORES PER TEAM BLOCK
# Win team  → fills Rank_*_Win columns only (Rank_*_Lose stays NaN)
# Loss team → fills Rank_*_Lose columns only (Rank_*_Win stays NaN)
print("\nAssigning avg scores to each team block...")

num_rows    = len(df)
num_matches = num_rows // 10
leftover    = num_rows % 10
if leftover:
    print(f"{leftover} leftover rows will be skipped.")

matched   = 0
unmatched = 0

for i in range(num_matches):
    match_start = i * 10

    for team_offset in [0, 5]:
        team_start = match_start + team_offset
        team_end   = team_start + 5

        anchor  = df.iloc[team_start]
        uid     = str(anchor.get("Unique_Identifier", "")).strip()
        rank    = str(anchor.get("assigned_rank", "")).upper().strip()
        win_raw = str(anchor.get("win", "")).strip().upper()

        # Determine which side to write
        result_suffix = "Win" if win_raw == "TRUE" else "Lose"

        # Lookup matching row
        mask = (
            (lookup["Unique_Identifier"] == uid) &
            (lookup["assigned_rank"]     == rank)
        )
        match_rows = lookup[mask]

        if match_rows.empty:
            unmatched += 1
            continue

        row = match_rows.iloc[0]

        # Only write columns matching result_suffix
        for lookup_col, master_col in zip(lookup_avg_cols, master_avg_cols):
            # lookup_col ends in _Win or _Lose
            if lookup_col.endswith(f"_{result_suffix}"):
                if lookup_col in row.index:
                    df.iloc[team_start:team_end, col_positions[master_col]] = row[lookup_col]

        matched += 1

print(f"\nMatched   : {matched} team blocks")
print(f"  Unmatched : {unmatched} team blocks")


# SAVE OUTPUT
df.to_csv(output_file, index=False)
print(f"\nSaved enriched master file: {output_file}")
print(f"   Total rows : {len(df)}")
print(f"   Total cols : {len(df.columns)}")
print("\nALL DONE.")
