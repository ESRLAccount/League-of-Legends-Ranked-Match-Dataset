import pandas as pd

# Path to your CSV file
#file_path = "0_Filter\Script & Data 08-18\MatchResumeMasterfileRanked_KillParticipant.csv"
#file_path = "0_Filter\Script & Data 08-18\MatchTimeline_masterfile_PositionwithRolePhase2024.csv"
#file_path = "Join_1/inner_join_output.csv"
file_path = "../0_Filter/Masterfile_withPingVisionMovementRank.csv"

# Read CSV
df = pd.read_csv(file_path)

# Get number of rows
num_rows = len(df)

print(f"The file '{file_path}' has {num_rows} rows.")
