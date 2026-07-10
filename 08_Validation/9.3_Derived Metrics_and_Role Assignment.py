#!/usr/bin/env python3
"""
Stage 3 — Derived Metrics & Role Assignment Validation
- Checks derived fields: ChampionType, assigned_rank, Unique_Identifier, win_single_value
  against resume for timeline and event files
"""

import os
import gc
import pandas as pd
import numpy as np

RESUME_FILE   = r"../3_Filter_1/MasterFile_Match_Resume_Updated_with_Rank_Level_Average_Scores_Filled.csv"
TIMELINE_FILE = r"../6_Join/Masterfile_MatchTimeline_Enriched_With_Ranks_UID_and_Average_Scores.csv"

KILLS_EVENTS = {
    "Champion Kills":                       r"../../8_Kills Events Data Enriched/enriched_MatchEvent_MasterFile_CHAMPION_KILL.csv",
    "Building Kills":                       r"../../8_Kills Events Data Enriched/enriched_MatchEvent_MasterFile_BUILDING_KILL.csv",
    "Elite Monster Kills":                  r"../../8_Kills Events Data Enriched/enriched_MatchEvent_MasterFile_ELITE_MONSTER_KILL.csv",
    "Champion Special Kills":               r"../../8_Kills Events Data Enriched/enriched_MatchEvent_MasterFile_CHAMPION_SPECIAL_KILL.csv",
    "Champion Kill Victim Damage Dealt":    r"../../8_Kills Events Data Enriched/enriched_MatchEvent_MasterFile_CHAMPION_KILL_victimDamageDealt.csv",
    "Champion Kill Victim Damage Received": r"../../8_Kills Events Data Enriched/enriched_MatchEvent_MasterFile_CHAMPION_KILL_victimDamageReceived.csv",
}

DERIVED_SAMPLE_SIZE = 100_000
CHUNKSIZE = 500_000

REPORT_FOLDER = "../9_Validation_Reports"
os.makedirs(REPORT_FOLDER, exist_ok=True)
REPORT_FILE = os.path.join(REPORT_FOLDER, "validation_report_stage3_derived_metrics.txt")

DERIVED_COMPARE_COLS = ["ChampionType", "assigned_rank", "Unique_Identifier", "win_single_value"]

issues = []
warnings = []
passes = []


def flag(label, msg, critical=True):
    tag = "❌" if critical else "⚠️ "
    entry = f"  {tag} {label}: {msg}"
    (issues if critical else warnings).append(entry)
    print(entry)


def ok(label, msg):
    entry = f"  ✅ {label}: {msg}"
    passes.append(entry)
    print(entry)


def section(title):
    bar = "=" * 70
    print(f"\n{bar}\n  {title}\n{bar}")


def find_col(columns, candidates):
    cols_lower = {c.lower(): c for c in columns}
    for c in candidates:
        if c.lower() in cols_lower:
            return cols_lower[c.lower()]
    return None


def validate_derived_metrics(df_other, df_resume, label, other_match_col, other_player_col,
                             resume_match_col="matchId", resume_player_col="participantId",
                             cols_to_check=DERIVED_COMPARE_COLS):
    print(f"\n  -- Derived metrics check: {label} vs Resume --")
    available_other = [c for c in cols_to_check if c in df_other.columns]
    available_resume = [c for c in cols_to_check if c in df_resume.columns]
    shared_cols = [c for c in cols_to_check if c in available_other and c in available_resume]
    if not shared_cols:
        flag(f"{label} derived check", f"None of {cols_to_check} exist in both files")
        return
    match_col_other  = find_col(df_other.columns,  [other_match_col, "matchId", "match_id"])
    player_col_other = find_col(df_other.columns,  [other_player_col, "participantId", "killerId", "killer_id"])
    match_col_res    = find_col(df_resume.columns, [resume_match_col, "matchId", "match_id"])
    player_col_res   = find_col(df_resume.columns, [resume_player_col, "participantId"])
    if not all([match_col_other, player_col_other, match_col_res, player_col_res]):
        flag(f"{label} derived check", f"Cannot resolve join keys: other({match_col_other}, {player_col_other}) resume({match_col_res}, {player_col_res})")
        return
    sample = df_other.sample(min(DERIVED_SAMPLE_SIZE, len(df_other)), random_state=42)
    other_lookup = sample[[match_col_other, player_col_other] + shared_cols].copy()
    resume_lookup = df_resume[[match_col_res, player_col_res] + shared_cols].copy()
    other_lookup = other_lookup.rename(columns={match_col_other: "__match__", player_col_other: "__player__"})
    resume_lookup = resume_lookup.rename(columns={match_col_res: "__match__", player_col_res: "__player__"})
    resume_lookup = resume_lookup.rename(columns={c: c + "_RES" for c in shared_cols})
    merged = other_lookup.merge(resume_lookup, on=["__match__", "__player__"], how="inner")
    if len(merged) == 0:
        flag(f"{label} derived check", "No rows matched on join keys")
        return
    ok(f"{label} derived join", f"{len(merged):,} rows matched for comparison")
    for col in shared_cols:
        res_col = col + "_RES"
        left = merged[col]
        right = merged[res_col]
        if pd.api.types.is_numeric_dtype(left) or pd.api.types.is_numeric_dtype(right):
            mismatch = (~np.isclose(pd.to_numeric(left, errors='coerce'), pd.to_numeric(right, errors='coerce'), equal_nan=True)).sum()
        else:
            mismatch = (left.astype(str) != right.astype(str)).sum()
        if mismatch > 0:
            bad_mask = ~(
                np.isclose(
                    pd.to_numeric(left, errors='coerce'),
                    pd.to_numeric(right, errors='coerce'),
                    equal_nan=True
                ) if pd.api.types.is_numeric_dtype(left) or pd.api.types.is_numeric_dtype(right)
                else (left.astype(str) == right.astype(str))
            )
            bad = merged.loc[bad_mask, ["__match__", "__player__"]].copy()
            if len(bad):
                grp = bad.groupby(["__match__", "__player__"], dropna=False).size().reset_index(name="rows")
                bad_info = grp.head(20).to_string(index=False)
            else:
                bad_info = "No sample rows available"
            flag(f"{label}.{col}", f"{mismatch:,} / {len(merged):,} sampled values differ from resume | grouped by match/player: {bad_info}", critical=False)
        else:
            ok(f"{label}.{col}", "All sampled values match resume")


def load_sample_from_large_file(filepath, sample_size):
    sampled = []
    per_chunk = max(1, sample_size // 30)
    for chunk in pd.read_csv(filepath, chunksize=CHUNKSIZE, low_memory=False):
        sampled.append(chunk.sample(min(per_chunk, len(chunk)), random_state=42))
    result = pd.concat(sampled, ignore_index=True)
    if len(result) > sample_size:
        result = result.sample(sample_size, random_state=42)
    return result


section("LOADING RESUME FILE")
if not os.path.isfile(RESUME_FILE):
    raise SystemExit(f"Resume file not found: {RESUME_FILE}")

df_resume = pd.read_csv(RESUME_FILE, low_memory=False)
ok("Resume loaded", f"{df_resume.shape[0]:,} rows x {df_resume.shape[1]} cols")

section("TIMELINE DERIVED METRICS")
if not os.path.isfile(TIMELINE_FILE):
    flag("Timeline", f"File not found: {TIMELINE_FILE}")
else:
    tl_sample = load_sample_from_large_file(TIMELINE_FILE, DERIVED_SAMPLE_SIZE)
    validate_derived_metrics(tl_sample, df_resume, "Timeline", other_match_col="match_id", other_player_col="participantId")
    del tl_sample
    gc.collect()

section("KILLS EVENTS DERIVED METRICS")
for label, fpath in KILLS_EVENTS.items():
    if not os.path.isfile(fpath):
        flag(label, f"File not found: {fpath}")
        continue
    df_event = pd.read_csv(fpath, low_memory=False)
    player_col = find_col(df_event.columns, ["participantId", "killerId", "killer_id"])
    match_col = find_col(df_event.columns, ["matchId", "match_id"])
    validate_derived_metrics(df_event, df_resume, label, other_match_col=match_col or "matchId", other_player_col=player_col or "participantId")
    del df_event
    gc.collect()

del df_resume

section("SUMMARY")
print(f"Passed  : {len(passes)}")
print(f"Warnings: {len(warnings)}")
print(f"Issues  : {len(issues)}")
if issues:
    print("\n-- Issues --")
    for x in issues:
        print(x)
if warnings:
    print("\n-- Warnings --")
    for x in warnings:
        print(x)

with open(REPORT_FILE, "w", encoding="utf-8") as f:
    f.write("STAGE 3 — DERIVED METRICS & ROLE ASSIGNMENT VALIDATION REPORT\n")
    f.write("=" * 70 + "\n\n")
    f.write(f"Passed  : {len(passes)}\n")
    f.write(f"Warnings: {len(warnings)}\n")
    f.write(f"Issues  : {len(issues)}\n\n")
    for x in passes:
        f.write(x + "\n")
    if warnings:
        f.write("\n-- Warnings --\n")
        for x in warnings:
            f.write(x + "\n")
    if issues:
        f.write("\n-- Issues --\n")
        for x in issues:
            f.write(x + "\n")
print(f"\nReport saved to: {REPORT_FILE}")
