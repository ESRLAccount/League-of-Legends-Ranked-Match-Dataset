import os
import pandas as pd
import gc

os.makedirs("5_Join", exist_ok=True)
os.makedirs("../../6_Join", exist_ok=True)

file_timeline = r"../0_Filter/Masterfile_MatchTimeline_PositionwithRolePhase2024.csv"
file_master   = "../3_Filter_1/MasterFile_Match_Resume_Updated_with_Rank_Level_Average_Scores_Filled.csv"
output_file   = "../6_Join/Masterfile_MatchTimeline_Enriched_With_Ranks_UID_and_Average_Scores.csv"
report_file   = "../6_Join/matches_with_missing_anchor_data.csv"

cols_to_merge = [
    "assigned_rank", "ChampionType", "PingScore", "CompositVisionScore",
    "movement", "RotationScore", "split_score", "Unique_Identifier",
    "win_single_value", "Team_Avg_PingScore", "Team_Avg_CompositVisionScore",
    "Team_Avg_Movement", "Team_Avg_RotationScore", "Team_Avg_SplitScore",
    "Rank_Avg_CompositVisionScore_Win",  "Rank_Avg_CompositVisionScore_Lose",
    "Rank_Avg_PingScore_Win",            "Rank_Avg_PingScore_Lose",
    "Rank_Avg_Movement_Win",             "Rank_Avg_Movement_Lose",
    "Rank_Avg_RotationScore_Win",        "Rank_Avg_RotationScore_Lose",
    "Rank_Avg_SplitScore_Win",           "Rank_Avg_SplitScore_Lose",
]

anchor_cols = [
    "Unique_Identifier", "win_single_value",
    "Team_Avg_PingScore", "Team_Avg_CompositVisionScore",
    "Team_Avg_Movement", "Team_Avg_RotationScore", "Team_Avg_SplitScore",
    "Rank_Avg_CompositVisionScore_Win",  "Rank_Avg_CompositVisionScore_Lose",
    "Rank_Avg_PingScore_Win",            "Rank_Avg_PingScore_Lose",
    "Rank_Avg_Movement_Win",             "Rank_Avg_Movement_Lose",
    "Rank_Avg_RotationScore_Win",        "Rank_Avg_RotationScore_Lose",
    "Rank_Avg_SplitScore_Win",           "Rank_Avg_SplitScore_Lose",
]

columns_to_check = [
    "assigned_rank", "ChampionType", "PingScore",
    "CompositVisionScore", "movement", "RotationScore", "split_score"
]

chunksize = 100_000

# ── STEP 1: Load master ───
print("=" * 60)
print("STEP 1: Loading master file...")
print("=" * 60)

master = pd.read_csv(file_master, low_memory=False)
master = master.rename(columns={"matchId": "match_id"})

available_merge_cols = ["match_id", "participantId"] + [
    c for c in cols_to_merge if c in master.columns
]
missing_from_master = [c for c in cols_to_merge if c not in master.columns]
if missing_from_master:
    print(f"  These cols not found in master and will be skipped: {missing_from_master}")

master = master[available_merge_cols]
print(f"  Master loaded: {len(master)} rows, {len(master.columns)} columns kept.")

# ── STEP 2 + 3: Join + Filter (combined into one pass) ───
print("\n" + "=" * 60)
print("STEP 2+3: Joining and filtering (combined, chunked)...")
print("=" * 60)

first_write = True
for chunk in pd.read_csv(file_timeline, chunksize=chunksize, low_memory=False):
    merged = chunk.merge(master, on=["match_id", "participantId"], how="left")

    cols_present = [c for c in columns_to_check if c in merged.columns]
    mask     = merged[cols_present].notna().any(axis=1)
    filtered = merged[mask]

    filtered.to_csv(
        "5_Join/per_minute_data_enriched_filtered.csv",
        mode="w" if first_write else "a",
        index=False,
        header=first_write
    )
    first_write = False
    print(f"  ✔ Processed & kept {len(filtered)} / {len(chunk)} rows")

print("Join + Filter complete.")
gc.collect()

# ── STEP 4: Build anchor table (lightweight — only participantId 1 & 6) ──
print("\n" + "=" * 60)
print("STEP 4: Building anchor table from filtered file...")
print("=" * 60)

anchor_rows = []
for chunk in pd.read_csv("5_Join/per_minute_data_enriched_filtered.csv",
                         chunksize=chunksize, low_memory=False):
    anchor_rows.append(chunk[chunk["participantId"].isin([1, 6])])

anchors = pd.concat(anchor_rows, ignore_index=True)
del anchor_rows
gc.collect()

anchors["team"] = anchors["participantId"].map({1: "Team1", 6: "Team2"})
available_anchor_cols = [c for c in anchor_cols if c in anchors.columns]

anchor_data = (
    anchors
    .groupby(["match_id", "team"], as_index=False)
    .first()
)[["match_id", "team"] + available_anchor_cols]

# Report missing anchors
missing_anchors = anchor_data[anchor_data[available_anchor_cols].isna().all(axis=1)]
if not missing_anchors.empty:
    missing_anchors[["match_id", "team"]].to_csv(report_file, index=False)
    print(f"  Anchor issues found — report saved: {report_file}")
else:
    print("  No missing anchor issues found.")

del anchors
gc.collect()

# ── STEP 5: Apply anchor correction + save output (chunked) ──
print("\n" + "=" * 60)
print("STEP 5: Applying anchor correction and saving output (chunked)...")
print("=" * 60)

first_write = True
total_rows  = 0

for chunk in pd.read_csv("5_Join/per_minute_data_enriched_filtered.csv",
                         chunksize=chunksize, low_memory=False):

    chunk["team"] = None
    chunk.loc[chunk["participantId"].between(1, 5),  "team"] = "Team1"
    chunk.loc[chunk["participantId"].between(6, 10), "team"] = "Team2"

    chunk = chunk.merge(
        anchor_data,
        on=["match_id", "team"],
        how="left",
        suffixes=("", "_anchor")
    )

    for c in available_anchor_cols:
        anchor_col = f"{c}_anchor"
        if anchor_col in chunk.columns:
            chunk[c] = chunk[c].fillna(chunk[anchor_col])

    drop_cols = [f"{c}_anchor" for c in available_anchor_cols] + ["team"]
    chunk.drop(columns=[c for c in drop_cols if c in chunk.columns], inplace=True)

    chunk.to_csv(
        output_file,
        mode="w" if first_write else "a",
        index=False,
        header=first_write
    )
    first_write  = False
    total_rows  += len(chunk)
    print(f"  Written chunk: {len(chunk)} rows (total so far: {total_rows})")

print(f"\n  Final file saved : {output_file}")
print(f"  Total rows       : {total_rows}")

# ── Cleanup ───
for tmp in ["5_Join/per_minute_data_enriched_filtered.csv"]:
    if os.path.exists(tmp):
        os.remove(tmp)

print("\nALL DONE.")
