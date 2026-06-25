#!/usr/bin/env python3
"""
Enrich event files with UID, behaviour metrics, and gameDuration
from a single master file. Output goes to one folder.
"""

import os
import sys
import pandas as pd

# ══════════════════════════════════════════════════════════════════════════════
# CONFIG — update these paths
# ══════════════════════════════════════════════════════════════════════════════

MASTER_FILE    = r"../../3_Filter_1/MasterFile_Match_Resume_with_Assigned_Ranks_and_Team_Averages_Filled.csv"
EVENT_FOLDER   = r"../../0_Filter/Kills Events Data"
OUTPUT_FOLDER  = r"../../8_Kills Events Data Enriched"
CHUNK_SIZE     = 100_000

# Keywords to match event filenames (case-insensitive)
EVENT_KEYWORDS = [
    "champion_kill", "elite_monster_kill", "building_kill", "champion_special_kill",
     "victimdamagedealt", "victimdamagereceived"   # ← uncomment if needed
]

# ══════════════════════════════════════════════════════════════════════════════
# HELPER
# ══════════════════════════════════════════════════════════════════════════════
matchid_candidates = ["matchId", "match_id", "matchID", "matchid"]
gamedur_candidates = ["gameDuration", "game_duration", "duration", "gameLength"]

def find_column(columns, candidates):
    cols_lower = {c.lower(): c for c in columns}
    for cand in candidates:
        if cand.lower() in cols_lower:
            return cols_lower[cand.lower()]
    return None

# ══════════════════════════════════════════════════════════════════════════════
# LOAD MASTER FILE
# ══════════════════════════════════════════════════════════════════════════════
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

if not os.path.isfile(MASTER_FILE):
    print(f" Master file not found: {MASTER_FILE}")
    sys.exit(1)

print(" Reading master file...")
master_df = pd.read_csv(MASTER_FILE)

# Columns to merge: matchId + participantId + behaviour metrics + gameDuration
game_col = find_column(list(master_df.columns), gamedur_candidates)
if game_col is None:
    raise RuntimeError(
        f"Could not find gameDuration column in master file.\n"
        f"Available columns: {list(master_df.columns)}"
    )

needed_cols = ["matchId", "participantId", game_col] + \
              list(master_df.columns[133:139]) + \
              list(master_df.columns[142:150])

# Remove duplicates while preserving order
needed_cols = list(dict.fromkeys(needed_cols))
master_df   = master_df[needed_cols]
print(f" Master reduced to {master_df.shape[1]} columns (includes '{game_col}')")

# ══════════════════════════════════════════════════════════════════════════════
# PROCESS EVENT FILES
# ══════════════════════════════════════════════════════════════════════════════
event_files = [
    f for f in sorted(os.listdir(EVENT_FOLDER))
    if f.lower().endswith(".csv") and any(k.lower() in f.lower() for k in EVENT_KEYWORDS)
]

if not event_files:
    print(f" No matching event files found in {EVENT_FOLDER}")
    sys.exit(0)

print(f"\n{'='*60}")
print(f"Processing {len(event_files)} event file(s)...")
print(f"{'='*60}")

for fname in event_files:
    fpath   = os.path.join(EVENT_FOLDER, fname)
    outpath = os.path.join(OUTPUT_FOLDER, f"enriched_{fname}")

    print(f"\n Processing: {fname}")

    if os.path.exists(outpath):
        os.remove(outpath)

    chunk_idx  = 0
    total_rows = 0

    try:
        for chunk in pd.read_csv(fpath, chunksize=CHUNK_SIZE):

            # Determine join key
            join_key = "killerId" if "killerId" in chunk.columns else (
                "participantId" if "participantId" in chunk.columns else None
                # "victimId" if "victimId" in chunk.columns else None  # ← uncomment if needed
            )
            if join_key is None:
                print(f" Skipped {fname} (no killerId or participantId column)")
                break

            # Merge all columns (behaviour metrics + gameDuration) in one step
            merged = chunk.merge(
                master_df,
                how="left",
                left_on=["matchId", join_key],
                right_on=["matchId", "participantId"],
                suffixes=("", "_master")
            )
            merged = merged.dropna(
                subset=master_df.columns.difference(["matchId", "participantId"])
            )
            # merged.drop(columns=["participantId"], inplace=True, errors="ignore")  # ← uncomment for victim damage files

            # Reorder: gameDuration as first column
            cols = list(merged.columns)
            if game_col in cols:
                cols.remove(game_col)
                merged = merged[[game_col] + cols]

            merged.to_csv(outpath, index=False, mode="a", header=(chunk_idx == 0))
            chunk_idx  += 1
            total_rows += len(merged)
            print(f"   Chunk {chunk_idx}: {len(merged)} rows written")

    except Exception as e:
        print(f" Error processing {fname}: {e}")
        continue

    print(f" Done: {outpath} | Total rows: {total_rows}")

print(f"\n All done! Enriched files saved to: {OUTPUT_FOLDER}")