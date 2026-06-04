
import os
import pandas as pd

os.makedirs("5_Join", exist_ok=True)


file_timeline = r"../0_Filter/Masterfile_MatchTimeline_PositionwithRolePhase2024.csv"
file_master   = "../3_Filter_1/MasterFile_Match_Resume_with_Assigned_Ranks_and_Team_Averages_Filled.csv"
output_file   = "../6_Join/Masterfile_MatchTimeline_Enriched_With_Ranks_UID_and_Average_Scores.csv"
report_file   = "../6_Join/matches_with_missing_anchor_data.csv"


# COLUMNS TO BRING FROM MASTER
cols_to_merge = [
    "assigned_rank",
    "ChampionType",
    "PingScore",
    "CompositVisionScore",
    "movement",
    "RotationScore",
    "split_score",
    "Unique_Identifier",
    "win_single_value",
    "Team_Avg_PingScore",
    "Team_Avg_CompositVisionScore",
    "Team_Avg_Movement",
    "Team_Avg_RotationScore",
    "Team_Avg_SplitScore",
    "Rank_Avg_CompositVisionScore_Win",  "Rank_Avg_CompositVisionScore_Lose",
    "Rank_Avg_PingScore_Win",            "Rank_Avg_PingScore_Lose",
    "Rank_Avg_Movement_Win",             "Rank_Avg_Movement_Lose",
    "Rank_Avg_RotationScore_Win",        "Rank_Avg_RotationScore_Lose",
    "Rank_Avg_SplitScore_Win",           "Rank_Avg_SplitScore_Lose",
]

# Columns to propagate via anchor correction (participantId 1 → Team1, 6 → Team2)
anchor_cols = [
    "Unique_Identifier",
    "win_single_value",
    "Team_Avg_PingScore",
    "Team_Avg_CompositVisionScore",
    "Team_Avg_Movement",
    "Team_Avg_RotationScore",
    "Team_Avg_SplitScore",
    "Rank_Avg_CompositVisionScore_Win",  "Rank_Avg_CompositVisionScore_Lose",
    "Rank_Avg_PingScore_Win",            "Rank_Avg_PingScore_Lose",
    "Rank_Avg_Movement_Win",             "Rank_Avg_Movement_Lose",
    "Rank_Avg_RotationScore_Win",        "Rank_Avg_RotationScore_Lose",
    "Rank_Avg_SplitScore_Win",           "Rank_Avg_SplitScore_Lose",
]

# --- STEP 1 — Load master file and rename matchId → match_id ---
print("=" * 60)
print("STEP 1: Loading master file...")
print("=" * 60)

master = pd.read_csv(file_master, low_memory=False)
master = master.rename(columns={"matchId": "match_id"})

# Keep only columns needed for merge (drop missing ones gracefully)
available_merge_cols = ["match_id", "participantId"] + [
    c for c in cols_to_merge if c in master.columns
]
missing_from_master = [c for c in cols_to_merge if c not in master.columns]
if missing_from_master:
    print(f"These cols not found in master and will be skipped: {missing_from_master}")

master = master[available_merge_cols]
print(f"  Master loaded: {len(master)} rows, {len(master.columns)} columns kept.")


# --- STEP 2 — Join timeline with master (chunk-wise to handle large file) ---
print("\n" + "=" * 60)
print("STEP 2: Joining timeline file with master file (chunked)...")
print("=" * 60)

chunksize   = 100_000
first_write = True

for chunk in pd.read_csv(file_timeline, chunksize=chunksize, low_memory=False):
    merged = chunk.merge(
        master,
        on=["match_id", "participantId"],
        how="left"
    )
    merged.to_csv(
        "5_Join/per_minute_data_enriched_temp.csv",
        mode="w" if first_write else "a",
        index=False,
        header=first_write
    )
    first_write = False
    print(f"  ✔ Processed chunk: {len(chunk)} rows")

print("Join complete.")

# --- STEP 3 — Filter: keep rows with at least one non-NaN
#           in assigned_rank / ChampionType / score cols ---
print("\n" + "=" * 60)
print("STEP 3: Filtering to rows with assigned rank / score data...")
print("=" * 60)

columns_to_check = [
    "assigned_rank", "ChampionType", "PingScore",
    "CompositVisionScore", "movement", "RotationScore", "split_score"
]

first_write = True
for chunk in pd.read_csv("5_Join/per_minute_data_enriched_temp.csv",
                         chunksize=chunksize, low_memory=False):
    cols_present = [c for c in columns_to_check if c in chunk.columns]
    mask     = chunk[cols_present].notna().any(axis=1)
    filtered = chunk[mask]
    filtered.to_csv(
        "5_Join/per_minute_data_enriched_filtered.csv",
        mode="w" if first_write else "a",
        index=False,
        header=first_write
    )
    first_write = False
    print(f"  ✔ Kept {len(filtered)} rows from chunk")

print("Filter complete.")

# --- STEP 4 — Anchor correction:
#   propagate anchor_cols from participantId 1 → Team1 (1-5)
#                              participantId 6 → Team2 (6-10) ---
print("\n" + "=" * 60)
print("STEP 4: Anchor correction — propagating team-level columns...")
print("=" * 60)

df = pd.read_csv("5_Join/per_minute_data_enriched_filtered.csv", low_memory=False)
print(f"  Loaded filtered file: {len(df)} rows.")

available_anchor_cols = [c for c in anchor_cols if c in df.columns]

# Extract anchors
anchors = df[df["participantId"].isin([1, 6])].copy()
anchors["team"] = anchors["participantId"].map({1: "Team1", 6: "Team2"})

anchor_data = (
    anchors
    .groupby(["match_id", "team"], as_index=False)
    .first()
)[["match_id", "team"] + available_anchor_cols]

# Report missing anchors
missing_anchors = anchor_data[anchor_data[available_anchor_cols].isna().all(axis=1)]
if not missing_anchors.empty:
    missing_anchors[["match_id", "team"]].to_csv(report_file, index=False)
    print(f" Anchor issues found — report saved: {report_file}")
else:
    print(" No missing anchor issues found.")

# Assign team labels
df["team"] = None
df.loc[df["participantId"].between(1, 5),  "team"] = "Team1"
df.loc[df["participantId"].between(6, 10), "team"] = "Team2"

# Merge anchors back
df = df.merge(
    anchor_data,
    on=["match_id", "team"],
    how="left",
    suffixes=("", "_anchor")
)

# Fill NaNs from anchor values
for c in available_anchor_cols:
    anchor_col = f"{c}_anchor"
    if anchor_col in df.columns:
        df[c] = df[c].fillna(df[anchor_col])

# Cleanup temp columns
drop_cols = [f"{c}_anchor" for c in available_anchor_cols] + ["team"]
df.drop(columns=[c for c in drop_cols if c in df.columns], inplace=True)

# --- STEP 5 — Save final output ---
print("\n" + "=" * 60)
print("STEP 5: Saving final output...")
print("=" * 60)

df.to_csv(output_file, index=False)
print(f"    Final file saved: {output_file}")
print(f"     Total rows : {len(df)}")
print(f"     Total cols : {len(df.columns)}")

# Clean up temp files
for tmp in ["5_Join/per_minute_data_enriched_temp.csv",
            "5_Join/per_minute_data_enriched_filtered.csv"]:
    if os.path.exists(tmp):
        os.remove(tmp)

print("\nALL DONE.")
