#!/usr/bin/env python3
"""
Stage 2 — Missing / Invalid Values & Duplicate Row Validation
- Checks missing values only in identity columns
- Checks true duplicate rows (identical across all columns)
- Reports matchId/match_id for warning rows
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

TIMELINE_TIME_COL = "time"
CHUNKSIZE = 500_000

REPORT_FOLDER = "../9_Validation_Reports"
os.makedirs(REPORT_FOLDER, exist_ok=True)
REPORT_FILE = os.path.join(REPORT_FOLDER, "validation_report_stage2_missing_invalid_duplicates.txt")

REQUIRED_IDENTITY_COLS = [
    "puuid", "matchId", "match_id", "participantId", "summonerId", "teamId",
    "gameDuration", "win", "mapId", "platformId", "assigned_rank",
    "Unique_Identifier", "victimId", "victim_id", "killerId", "killer_id"
]

DOMAIN_RULES = {
    "participantId": (1, 10),
    "killerId": (1, 10),
    "victimId": (1, 10),
    "gameDuration": (1, None),
    "timestamp": (0, None),
    "time": (0, None),
}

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


def nulls_in_identity_only(df, label, identity_cols, id_candidates=None, player_col_candidates=None):
    print(f"\n  -- Null check (identity columns only): {label} --")
    present = [c for c in identity_cols if c in df.columns]
    if not present:
        flag(f"{label} identity nulls", "No configured identity columns found")
        return
    bad = df[present].isnull().sum()
    bad = bad[bad > 0]
    if len(bad) == 0:
        ok(f"{label} identity nulls", "No NaN/null in identity columns")
        return
    for col, cnt in bad.items():
        summary = ""
        if id_candidates and player_col_candidates:
            for cand in id_candidates:
                if cand in df.columns:
                    for pc in player_col_candidates:
                        if pc in df.columns:
                            tmp = df.loc[df[col].isna(), [cand, pc]].copy()
                            if len(tmp):
                                grp = tmp.groupby([cand, pc], dropna=False).size().reset_index(name='rows')
                                summary = "\n" + grp.head(10).to_string(index=False)
                                break
                    if summary:
                        break
        flag(f"{label}.{col}", f"{cnt:,} NaN/null values in identity column{summary}", critical=False)


def string_na_scan(df, label):
    print(f"\n  -- String NA scan: {label} --")
    na_literals = {"NA", "N/A", "n/a", "na", "Na", "NaN", "nan", "NULL", "null"}
    found = {}
    for col in df.select_dtypes(include="object").columns:
        cnt = df[col].isin(na_literals).sum()
        if cnt > 0:
            found[col] = cnt
    if found:
        for col, cnt in found.items():
            flag(f"{label}.{col}", f"{cnt:,} string NA literals")
    else:
        ok(f"{label} string-NA", "No string NA literals found")


def report_nulls_and_string_na(null_counts, string_na, label):
    print(f"\n  -- Null / string-NA scan: {label} --")
    bad_nulls = null_counts[null_counts > 0]
    if len(bad_nulls) > 0:
        for col, cnt in bad_nulls.items():
            flag(f"{label}.{col}", f"{cnt:,} NaN/null values", critical=False)
    else:
        ok(f"{label} nulls", "No NaN/null in scanned columns")
    if string_na:
        for col, cnt in string_na.items():
            flag(f"{label}.{col}", f"{cnt:,} string 'NA' literal values", critical=False)
    else:
        ok(f"{label} string-NA", "No string 'NA' literals found")


def report_true_duplicates(df, label, key_cols=None, max_show=5):
    print(f"\n  -- Duplicate rows: {label} --")
    dup_mask = df.duplicated(keep=False)
    dup_df = df[dup_mask].copy()
    if len(dup_df) == 0:
        ok(f"{label} duplicates", "No duplicate rows found")
        return
    if key_cols:
        available = [c for c in key_cols if c in dup_df.columns]
        if available:
            group_sizes = dup_df.groupby(available, dropna=False).size().reset_index(name="duplicate_count")
            top = group_sizes.sort_values("duplicate_count", ascending=False).head(max_show)
            flag(f"{label} duplicates", f"{len(dup_df):,} duplicated rows across all columns. Top duplicate keys:\n{top.to_string(index=False)}")
        else:
            flag(f"{label} duplicates", f"{len(dup_df):,} duplicated rows across all columns; key columns unavailable")
    else:
        flag(f"{label} duplicates", f"{len(dup_df):,} duplicated rows across all columns")
    sample = dup_df.head(max_show)
    print(f"\n    Sample duplicate rows ({min(max_show, len(sample))} shown):")
    print(sample.to_string(index=False))


def scan_invalid_values(df):
    results = {}
    for col, (min_val, max_val) in DOMAIN_RULES.items():
        if col not in df.columns:
            continue
        s = pd.to_numeric(df[col], errors="coerce")
        below = int((s < min_val).sum())
        above = int((s > max_val).sum()) if max_val is not None else 0
        if below or above:
            results[col] = {"below_min": below, "above_max": above,
                            "min_allowed": min_val, "max_allowed": max_val}
    return results


def report_invalid_values(invalid_dict, label):
    print(f"\n  -- Domain range check: {label} --")
    if not invalid_dict:
        ok(f"{label} domain ranges", "All values within expected ranges")
        return
    for col, info in invalid_dict.items():
        if info["below_min"] > 0:
            flag(f"{label}.{col}", f"{info['below_min']:,} values below minimum ({info['min_allowed']})", critical=False)
        if info["above_max"] > 0:
            flag(f"{label}.{col}", f"{info['above_max']:,} values above maximum ({info['max_allowed']})", critical=False)


def chunked_full_scan(filepath):
    actual_rows = 0
    col_list = None
    null_acc = None
    string_na_acc = {}
    invalid_acc = {}
    for chunk in pd.read_csv(filepath, chunksize=CHUNKSIZE, low_memory=False):
        actual_rows += len(chunk)
        if col_list is None:
            col_list = chunk.columns.tolist()
            null_acc = pd.Series(0, index=col_list, dtype=int)
        null_acc += chunk.isnull().sum().reindex(col_list, fill_value=0)
        for col in chunk.select_dtypes(include='object').columns:
            cnt = chunk[col].isin({"NA", "N/A", "n/a", "na", "Na", "NaN", "nan", "NULL", "null"}).sum()
            if cnt > 0:
                string_na_acc[col] = string_na_acc.get(col, 0) + int(cnt)
        chunk_inv = scan_invalid_values(chunk)
        for col, info in chunk_inv.items():
            if col not in invalid_acc:
                invalid_acc[col] = {"below_min": 0, "above_max": 0, "min_allowed": info["min_allowed"], "max_allowed": info["max_allowed"]}
            invalid_acc[col]["below_min"] += info["below_min"]
            invalid_acc[col]["above_max"] += info["above_max"]
    return actual_rows, col_list, null_acc, string_na_acc, invalid_acc


section("RESUME FILE VALIDATION")
if not os.path.isfile(RESUME_FILE):
    raise SystemExit(f"Resume file not found: {RESUME_FILE}")

df_resume = pd.read_csv(RESUME_FILE, low_memory=False)
nulls_in_identity_only(df_resume, "Resume", REQUIRED_IDENTITY_COLS)
string_na_scan(df_resume, "Resume")
report_invalid_values(scan_invalid_values(df_resume), "Resume")
report_true_duplicates(df_resume, "Resume", key_cols=["matchId", "participantId"])
del df_resume

section("TIMELINE FILE VALIDATION")
if not os.path.isfile(TIMELINE_FILE):
    flag("Timeline", f"File not found: {TIMELINE_FILE}")
else:
    tl_rows, tl_cols, tl_nulls, tl_sna, tl_inv = chunked_full_scan(TIMELINE_FILE)
    tl_df_head = pd.read_csv(TIMELINE_FILE, nrows=1)
    match_col = find_col(tl_df_head.columns, ["match_id", "matchId"])
    nulls_in_identity_only(pd.read_csv(TIMELINE_FILE), "Timeline", REQUIRED_IDENTITY_COLS, id_candidates=[match_col] if match_col else None, player_col_candidates=["participantId", "killerId", "victimId"])
    report_nulls_and_string_na(tl_nulls, tl_sna, "Timeline")
    if match_col and "teamPosition" in tl_cols and tl_nulls.get("teamPosition", 0) > 0:
        tl_full = pd.read_csv(TIMELINE_FILE, usecols=[match_col, "teamPosition", "participantId"], low_memory=False)
        bad = tl_full.loc[tl_full["teamPosition"].isna(), [match_col, "participantId"]].copy()
        grp = bad.groupby([match_col, "participantId"], dropna=False).size().reset_index(name="rows")
        flag("Timeline.teamPosition",
             f"{int(tl_nulls['teamPosition']):,} NaN/null values\n{grp.head(10).to_string(index=False)}",
             critical=False)
    report_invalid_values(tl_inv, "Timeline")
    report_true_duplicates(pd.read_csv(TIMELINE_FILE), "Timeline", key_cols=["match_id", TIMELINE_TIME_COL, "participantId"])

section("KILLS EVENTS FILES")
for label, fpath in KILLS_EVENTS.items():
    if not os.path.isfile(fpath):
        flag(label, f"File not found: {fpath}")
        continue
    df_event = pd.read_csv(fpath, low_memory=False)
    match_col = find_col(df_event.columns, ["matchId", "match_id"])
    nulls_in_identity_only(df_event, label, REQUIRED_IDENTITY_COLS, id_candidates=[match_col] if match_col else None, player_col_candidates=["participantId", "killerId", "victimId"])
    string_na_scan(df_event, label)
    report_invalid_values(scan_invalid_values(df_event), label)
    key_cols = [c for c in [find_col(df_event.columns, ["matchId", "match_id"]), find_col(df_event.columns, ["participantId", "killerId", "killer_id"]), find_col(df_event.columns, ["timestamp", "time"]) ] if c]
    report_true_duplicates(df_event, label, key_cols=key_cols)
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
    f.write("STAGE 2 — MISSING/INVALID VALUES & DUPLICATES REPORT\n")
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
