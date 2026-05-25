import pandas as pd
import numpy as np
import os

input_folder  = "../../4_Filter_2_Composition_With_Average_Scores"
output_folder = "../../5.4_Drawing_Ranked_Tables_of_UID_Wise_Average_Scores"
os.makedirs(output_folder, exist_ok=True)
output_excel  = os.path.join(output_folder, "output_tables.xlsx")

score_types = [
    "Avg_CompositVisionScore",
    "Avg_PingScore",
    "Avg_Movement",
    "Avg_RotationScore",
    "Avg_SplitScore",
]

with pd.ExcelWriter(output_excel, engine="xlsxwriter") as writer:
    for file in os.listdir(input_folder):
        if not file.endswith(".csv"):
            continue

        rank      = file.split("_")[0].capitalize()
        file_path = os.path.join(input_folder, file)
        df        = pd.read_csv(file_path)

        required_cols = ["Unique_Identifier", "Win", "Lose"]
        if any(col not in df.columns for col in required_cols):
            print(f"Missing required columns in {file}, skipping...")
            continue

        skip = False
        for score in score_types:
            if f"{score}_Win" not in df.columns or f"{score}_Lose" not in df.columns:
                print(f"Missing win/loss columns for {score} in {file}, skipping...")
                skip = True
                break
        if skip:
            continue

        df = df.head(5)

        rows = []
        index_labels = []

        for score in score_types:
            val_row = []
            pct_row = []
            for _, row in df.iterrows():
                win_val  = row.get(f"{score}_Win",  0)
                loss_val = row.get(f"{score}_Lose", 0)
                total_val = win_val + loss_val
                win_pct  = (win_val  / total_val * 100) if total_val else 0
                loss_pct = (loss_val / total_val * 100) if total_val else 0
                val_row.extend([win_val,  loss_val])
                pct_row.extend([win_pct,  loss_pct])
            rows.append(val_row)
            index_labels.append(score.replace("Avg_", "").replace("Composit", "Comp") + " (Value)")
            rows.append(pct_row)
            index_labels.append(score.replace("Avg_", "").replace("Composit", "Comp") + " (%age)")

        headers = []
        for _, row in df.iterrows():
            uid = row["Unique_Identifier"]
            headers.extend([f"{uid} (Win)", f"{uid} (Lose)"])

        result_df = pd.DataFrame(rows, index=index_labels, columns=headers)

        result_df.to_excel(
            writer,
            sheet_name=rank,
            startrow=4,
            startcol=0,
            index=True,
            header=False
        )

        workbook  = writer.book
        worksheet = writer.sheets[rank]

        center_bold = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter'})
        header_fmt  = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter'})
        num_fmt     = workbook.add_format({'num_format': '0.00'})
        int_fmt     = workbook.add_format({'num_format': '0', 'bold': True, 'align': 'center'})
        bold_center = workbook.add_format({'bold': True, 'align': 'center'})

        worksheet.merge_range(0, 0, 3, 0, "Variables", center_bold)

        col = 1
        for i, (_, row) in enumerate(df.iterrows(), start=1):
            uid = row["Unique_Identifier"]
            worksheet.merge_range(0, col, 0, col + 1, f"Comp{i}", center_bold)
            worksheet.merge_range(1, col, 1, col + 1, uid, center_bold)
            worksheet.write(2, col,     "Win",  header_fmt)
            worksheet.write(2, col + 1, "Lose", header_fmt)
            worksheet.write(3, col,     int(row["Win"]),  int_fmt)
            worksheet.write(3, col + 1, int(row["Lose"]), int_fmt)
            col += 2

        worksheet.write(3, 0, "Matches", bold_center)

        first_data_col = 1
        last_data_col  = 1 + len(headers) - 1
        worksheet.set_column(first_data_col, last_data_col, None, num_fmt)

print("Excel file created successfully.")