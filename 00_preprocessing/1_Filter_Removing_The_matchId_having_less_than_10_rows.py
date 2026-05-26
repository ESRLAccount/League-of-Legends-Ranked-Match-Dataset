import os
import pandas as pd

file_path = "../0_Filter/Masterfile_Match_Resume_withPingVisionMovementRank.csv"
out_folder = "../1_Filter_1"
os.makedirs(out_folder, exist_ok=True)
filtered_csv = os.path.join(out_folder, "Masterfile_Match_Resume_withPingVisionMovementRank_Filtered.csv")
removed_txt = os.path.join(out_folder, "removed_matches_less_than_10_rows.txt")


df = pd.read_csv(file_path, low_memory=False)
df.columns = df.columns.str.strip()

# --- Detect match ID column ---
if 'match_id' in df.columns:
    match_col = 'match_id'
elif 'matchId' in df.columns:
    match_col = 'matchId'
else:
    raise KeyError("Could not find 'match_id' or 'matchId' column in input file.")

# --- Count rows per match ---
match_counts = df.groupby(match_col).size().reset_index(name='row_count')

# --- Identify matches with <10 rows ---
short_matches = match_counts[match_counts['row_count'] < 10]
short_match_ids = short_matches[match_col].tolist()

# --- Remove these matches from the main DataFrame ---
filtered_df = df[~df[match_col].isin(short_match_ids)].copy()

# --- Save filtered CSV ---
filtered_df.to_csv(filtered_csv, index=False)

# --- Save removed matches info ---
with open(removed_txt, "w", encoding="utf-8") as f:
    if not short_matches.empty:
        f.write("Removed matches with less than 10 rows:\n")
        for _, row in short_matches.iterrows():
            f.write(f"{row[match_col]}, {row['row_count']} rows\n")
    else:
        f.write("No matches with less than 10 rows were found.\n")

# --- Print summary ---
print(f"Filtered CSV saved: {filtered_csv}")
print(f"Removed matches info saved: {removed_txt}")
print(f"Number of matches removed: {len(short_match_ids)}")
