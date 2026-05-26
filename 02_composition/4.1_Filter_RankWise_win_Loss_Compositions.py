
import pandas as pd
import os
from collections import Counter
import time

start_time = time.time()

input_file    = os.path.join("../3_Filter_1", "MasterFile_Match_Resume_with_Assigned_Ranks_and_Team_Averages_Filled.csv")
output_folder = "../4_Filter_1_RankWise_ALL_Compositions_WinLoss"
os.makedirs(output_folder, exist_ok=True)

# ChampionType encoding map
encoding = {
    "Controller" : "Ct",
    "Fighter"    : "Ft",
    "Mage"       : "Mg",
    "Marksman"   : "Mn",
    "Slayer"     : "Sr",
    "Specialist" : "St",
    "Tank"       : "Tk",
}


df = pd.read_csv(input_file, low_memory=False)

# Extract base rank (e.g., "GOLD" from "GOLD I")
df['assigned_rank'] = df['assigned_rank'].astype(str).str.extract(r'(\w+)')

# Get all champion types appearing in the dataset
all_champion_types = sorted(df['ChampionType'].dropna().unique())

# Storage per rank
rank_records = {}


# PROCESS MATCHES (10 rows = 2 teams)
for i in range(0, len(df) - 5, 10):
    match_df = df.iloc[i:i+10]

    team1 = match_df.iloc[:5]
    team2 = match_df.iloc[5:]

    assigned_rank = match_df['assigned_rank'].iloc[0]

    if assigned_rank not in rank_records:
        rank_records[assigned_rank] = []

    for team_df in [team1, team2]:

        if team_df['ChampionType'].isna().any():
            continue

        types  = team_df['ChampionType'].tolist()
        counts = Counter(types)

        comp_dict = {f"ChampionType_{ct}": counts.get(ct, 0) for ct in all_champion_types}

        win_flag  = int(team_df['win'].all())
        loss_flag = int(not win_flag)

        rank_records[assigned_rank].append({
            **comp_dict,
            "Win"  : win_flag,
            "Loss" : loss_flag
        })


# AGGREGATE AND SAVE OUTPUTS
def row_to_uid(row, all_champion_types):
    parts = []
    for ct in all_champion_types:
        col   = f"ChampionType_{ct}"
        count = int(row[col])
        parts.extend([encoding.get(ct, "??")] * count)
    return "".join(sorted(parts))

for rank, records in rank_records.items():

    df_rank = pd.DataFrame(records)

    champion_cols = [col for col in df_rank.columns if col.startswith("ChampionType_")]

    # Group by full champion distribution
    grouped = (
        df_rank.groupby(champion_cols)
        .agg({"Win": "sum", "Loss": "sum"})
        .reset_index()
    )
    grouped["Total"] = grouped["Win"] + grouped["Loss"]

    # Sort by Wins descending
    grouped = grouped.sort_values("Win", ascending=False).reset_index(drop=True)

    # Build Unique_Identifier from champion type counts (sorted alphabetically)
    grouped["Unique_Identifier"] = grouped.apply(
        lambda row: row_to_uid(row, all_champion_types), axis=1
    )

    # Column order
    ordered_cols = champion_cols + ["Unique_Identifier", "Win", "Loss", "Total"]
    grouped = grouped[ordered_cols]

    # Save CSV
    output_path = os.path.join(output_folder, f"{rank}_ALL_compositions_win_loss.csv")
    grouped.to_csv(output_path, index=False)
    print(f"Saved: {output_path}")

print("Finished generating ALL composition win/loss files per rank.")
print(f"Total time: {time.time() - start_time:.2f} seconds")
