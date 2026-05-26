import pandas as pd
import numpy as np
import os
from collections import Counter


input_file    = os.path.join("../2_Filter_1", "MasterFile_Match_Resume_Matches_with_at_least_3_ranks_per_match.csv")
output_folder = "../3_Filter_1"
final_output  = os.path.join(output_folder, "MasterFile_Match_Resume_with_Assigned_Ranks_and_Team_Averages_Filled.csv")
os.makedirs(output_folder, exist_ok=True)


# --- STEP 1 — Assign rank per team of 10 ---
print("=" * 60)
print("STEP 1: Assigning ranks per team...")
print("=" * 60)

df = pd.read_csv(input_file, low_memory=False)
print(f"Loaded {len(df)} rows from input.")

rank_col           = 'rank'           # column in CSV containing rank (e.g. Diamond, Gold)
level_col          = 'level'          # column in CSV containing level (e.g. I, II, III, IV)
adjusted_point_col = 'adjustedPoints'
level_order        = {'I': 1, 'II': 2, 'III': 3, 'IV': 4}

def select_assigned_values(team_df):
    valid_df = team_df.dropna(subset=[rank_col, level_col, adjusted_point_col]).copy()
    if valid_df.empty:
        return None, None, None
    rank_counts       = Counter(valid_df[rank_col])
    max_count         = max(rank_counts.values())
    most_common_ranks = [r for r, c in rank_counts.items() if c == max_count]
    rank_filtered     = valid_df[valid_df[rank_col].isin(most_common_ranks)].copy()
    rank_filtered['level_num'] = rank_filtered[level_col].map(level_order)
    best_level_num    = rank_filtered['level_num'].min()
    level_filtered    = rank_filtered[rank_filtered['level_num'] == best_level_num]
    selected_row      = level_filtered.loc[level_filtered[adjusted_point_col].idxmax()]
    return selected_row[adjusted_point_col], selected_row[level_col], selected_row[rank_col]

new_rows = []
for i in range(0, len(df) - 5, 10):
    team_df  = df.iloc[i:i+10].copy()
    assigned = select_assigned_values(team_df)
    if assigned == (None, None, None):
        team_df['assigned_rank'] = ""
    else:
        _, _, rank_val           = assigned
        team_df['assigned_rank'] = rank_val
    new_rows.append(team_df)

df = pd.concat(new_rows, ignore_index=True)
df = df.reset_index(drop=True)
print(f"Step 1 complete. Rows: {len(df)}")


# --- STEP 2 — Per-team features Assignment ---
#   Unique_Identifier, Team_Avg scores, win_single_value
#   Broadcast each to its team block of 5 rows

print("\n" + "=" * 60)
print("STEP 2: Computing per-team features...")
print("=" * 60)

print("First 10 ChampionType values:", df["ChampionType"].iloc[0:10].tolist())
print("First 10 PingScore values:",    df["PingScore"].iloc[0:10].tolist())

encoding = {
    "Controller" : "Ct",
    "Fighter"    : "Ft",
    "Mage"       : "Mg",
    "Marksman"   : "Mn",
    "Slayer"     : "Sr",
    "Specialist" : "St",
    "Tank"       : "Tk",
}

score_cols = {
    "Team_Avg_PingScore"           : "PingScore",
    "Team_Avg_CompositVisionScore" : "CompositVisionScore",
    "Team_Avg_Movement"            : "movement",
    "Team_Avg_RotationScore"       : "RotationScore",
    "Team_Avg_SplitScore"          : "split_score",
}

# Initialise new columns
df["Unique_Identifier"] = ""
df["win_single_value"]  = np.nan
for new_col in score_cols:
    df[new_col] = np.nan

# Cache column positions once
uid_col_pos     = df.columns.get_loc("Unique_Identifier")
win_col_pos     = df.columns.get_loc("win_single_value")
score_positions = {new_col: df.columns.get_loc(new_col) for new_col in score_cols}

num_rows    = len(df)
num_matches = num_rows // 10
leftover    = num_rows % 10
if leftover > 0:
    print(f"Warning: {leftover} leftover rows will be skipped.")

for i in range(num_matches):
    match_start = i * 10

    for team_offset in [0, 5]:
        team_start = match_start + team_offset
        team_end   = team_start + 5

        # Unique_Identifier
        uid_parts = []
        for idx in range(team_start, team_end):
            ct = str(df.iloc[idx]["ChampionType"]).strip()
            uid_parts.append(encoding.get(ct, "??"))
        uid = "".join(sorted(uid_parts))
        df.iloc[team_start:team_end, uid_col_pos] = uid

        # win_single_value
        if "win" in df.columns:
            win_val = df.iloc[team_start]["win"]
            df.iloc[team_start:team_end, win_col_pos] = win_val

        # Team_Avg scores
        for new_col, src_col in score_cols.items():
            if src_col in df.columns:
                vals    = pd.to_numeric(df.iloc[team_start:team_end][src_col], errors="coerce")
                avg_val = vals.mean()
                df.iloc[team_start:team_end, score_positions[new_col]] = avg_val

print(f"Step 2 complete.")


# SAVE FINAL OUTPUT

print("\n" + "=" * 60)
print("Saving final output...")
print("=" * 60)

df.to_csv(final_output, index=False)
print(f"Final file saved: {final_output}")
print(f"   Total rows : {len(df)}")
print(f"   Total cols : {len(df.columns)}")
print("\nALL STEPS COMPLETE.")