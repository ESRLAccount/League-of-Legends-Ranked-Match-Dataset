#!/usr/bin/env python3
"""
Stage 1 — Dataset Completeness & Schema Validation
- Validates shapes
- Validates required columns present
"""

import os
import pandas as pd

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

EXPECTED_SHAPE = {
    "Resume":                               (527_040,    160),
    "Timeline":                             (14_257_354,  18),
    "Champion Kills":                       (2_840_495,   24),
    "Building Kills":                       (504_918,     17),
    "Elite Monster Kills":                  (563_789,     30),
    "Champion Special Kills":               (404_395,     15),
    "Champion Kill Victim Damage Dealt":    (14_025_978,  18),
    "Champion Kill Victim Damage Received": (24_811_986,  18)
}

RANK_COL = "assigned_rank"
UNIQUE_ID_COL = "Unique_Identifier"
CHUNKSIZE = 500_000

REPORT_FOLDER = "../9_validation_reports"
os.makedirs(REPORT_FOLDER, exist_ok=True)
REPORT_FILE = os.path.join(REPORT_FOLDER, "validation_report_stage1_shape_schema.txt")

REQUIRED_COLS_RESUME = ["matchId", "participantId", RANK_COL, UNIQUE_ID_COL]
REQUIRED_COLS_TIMELINE = ["match_id", "participantId", RANK_COL, UNIQUE_ID_COL]
REQUIRED_COLS_EVENTS = ["matchId", RANK_COL, UNIQUE_ID_COL]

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


def validate_shape(actual_rows, actual_cols, label):
    exp_rows, exp_cols = EXPECTED_SHAPE[label]
    if actual_rows != exp_rows:
        flag(f"{label} rows", f"Expected {exp_rows:,} got {actual_rows:,}")
    else:
        ok(f"{label} rows", f"{actual_rows:,} correct")
    if actual_cols != exp_cols:
        flag(f"{label} cols", f"Expected {exp_cols} got {actual_cols}")
    else:
        ok(f"{label} cols", f"{actual_cols} correct")


def validate_required_cols(columns, label, required):
    print(f"\n  -- Required columns: {label} --")
    for col in required:
        if col in columns:
            ok(f"{label}.{col}", "Present")
        else:
            flag(f"{label}.{col}", "MISSING")


def chunked_shape_scan(filepath):
    actual_rows = 0
    col_list = None
    for chunk in pd.read_csv(filepath, chunksize=CHUNKSIZE, low_memory=False):
        actual_rows += len(chunk)
        if col_list is None:
            col_list = chunk.columns.tolist()
    return actual_rows, col_list


section("RESUME FILE VALIDATION")
if not os.path.isfile(RESUME_FILE):
    raise SystemExit(f"Resume file not found: {RESUME_FILE}")

df_resume = pd.read_csv(RESUME_FILE, low_memory=False)
ok("Resume loaded", f"{df_resume.shape[0]:,} rows x {df_resume.shape[1]} cols")
validate_shape(df_resume.shape[0], df_resume.shape[1], "Resume")
validate_required_cols(df_resume.columns, "Resume", REQUIRED_COLS_RESUME)
del df_resume

section("TIMELINE FILE VALIDATION")
if not os.path.isfile(TIMELINE_FILE):
    flag("Timeline", f"File not found: {TIMELINE_FILE}")
else:
    tl_rows, tl_cols = chunked_shape_scan(TIMELINE_FILE)
    validate_shape(tl_rows, len(tl_cols), "Timeline")
    validate_required_cols(tl_cols, "Timeline", REQUIRED_COLS_TIMELINE)

section("KILLS EVENTS FILES")
for label, fpath in KILLS_EVENTS.items():
    if not os.path.isfile(fpath):
        flag(label, f"File not found: {fpath}")
        continue
    df_event = pd.read_csv(fpath, low_memory=False)
    ok(f"{label} loaded", f"{df_event.shape[0]:,} rows x {df_event.shape[1]} cols")
    validate_shape(df_event.shape[0], df_event.shape[1], label)
    validate_required_cols(df_event.columns, label, REQUIRED_COLS_EVENTS)
    del df_event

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
    f.write("STAGE 1 — SHAPE & SCHEMA VALIDATION REPORT\n")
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
