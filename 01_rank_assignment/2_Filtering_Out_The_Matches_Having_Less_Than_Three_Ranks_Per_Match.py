import os
import pandas as pd

input_file = "../1_Filter_1/Masterfile_Match_Resume_withPingVisionMovementRank_Filtered.csv"
output_folder = "../2_Filter_1"
output_csv = os.path.join(output_folder, "Matches_with_at_least_3_ranks_per_match.csv")
output_txt = os.path.join(output_folder, "selected_team_row_ranges.txt")

# Columns that must be non-null to count a player as "having ranks/data"
columns_of_interest = ['adjustedPoints', 'level', 'rank']

# --- Step 1: Load data ---
df = pd.read_csv(input_file, low_memory=False)

# --- Step 2: Ensure output folder exists ---
os.makedirs(output_folder, exist_ok=True)

selected_matches = []   # to store full 10-row matches
row_ranges = []         # to store 1-based row ranges for kept matches

n_rows = len(df)

# --- Step 3: Process matches in blocks of 10 rows ---
for i in range(0, n_rows, 10):
    match_df = df.iloc[i:i + 10]

    # If we don't have a full block of 10 rows at the end, skip it
    if len(match_df) < 10:
        break

    # Team 1 = first 5 rows, Team 2 = next 5 rows
    team1 = match_df.iloc[0:5]
    team2 = match_df.iloc[5:10]

    # Count players with all required columns non-null
    team1_valid = team1[columns_of_interest].notna().all(axis=1).sum()
    team2_valid = team2[columns_of_interest].notna().all(axis=1).sum()

    # Check conditions: at least 3 per team, so at least 6 in total
    if (team1_valid + team2_valid >= 3):
        selected_matches.append(match_df)

        # Store 1-based Excel-style row numbers (including header assumed above this file)
        # If df row index 0 corresponds to Excel row 2, then add 2:
        start_row = i + 2
        end_row = i + 11       # inclusive of 10 rows
        row_ranges.append(f"{start_row},{end_row}")

# --- Step 4: Write output files ---
if selected_matches:
    # Concatenate all kept matches (each is 10 rows)
    output_df = pd.concat(selected_matches, ignore_index=True)
    output_df.to_csv(output_csv, index=False)

    # Save the row ranges
    with open(output_txt, 'w') as f:
        for line in row_ranges:
            f.write(line + "\n")

    print(f"Filtered matches saved to: {output_csv}")
    print(f"Row ranges saved to: {output_txt}")
else:
    print("No matches met the criteria.")
