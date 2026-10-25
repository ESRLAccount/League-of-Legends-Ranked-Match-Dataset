# League of Legends Ranked Match Dataset — Code Repository

## Overview

This repository contains the full preprocessing pipeline,
feature extraction scripts, composition analysis, and
spatial heatmap generation code for the League of Legends
ranked match dataset described in:

> (Paper Citation with DOI will go here).

The dataset files are deposited separately on Zenodo:

> **Title:** League of Legends Ranked Match Dataset 
> **DOI:** https://doi.org/10.5281/zenodo.20429836

## Repository Structure

```
LoL-Ranked-Match-Dataset/
│
├── 00_preprocessing/
│ ├── 0_Filter_Counting The Number of Rows.py
│ └── 1_Filter_Removing_The_matchId_having_less_than_10_rows.py
│
├── 01_rank_assignment/
│ ├── 2_Filtering_Out_The_Matches_Having_Less_Than_Three_Ranks_Per_Match.py
│ └── 3_Rank_Composition_and_Team_Level_Average_Scores_Assignment.py
│
├── 02_composition/
│ └── 4.1_Filter_RankWise_win_Loss_Compositions.py
│
├── 03_feature_extraction/
│ ├── 4.2_Composition_Level_Score_Averages.py
│ └── 4.3_Assign_Rank_Level_Average_Scores_to_Master_File.py
│
├── 04_analysis/
│ ├── win_loss_compositions/
│ │ ├── 5.1_Drawing Champion Composition_winning.py
│ │ ├── 5.2_Drawing Champion Composition_Losing.py
│ │ └── 5.3_Drawing Champion Composition_win vs lose.py
│ └── feature_tables/
│ └── 5.4_Drawing_Tables_Avg_of_Averages.py
│
├── 05_spatial_join/
│ └── 6_Assigning_Ranks_Compositions_and_Average_Scores_to_Timeline_Data.py
│
├── 06_heatmaps/
│ └── 7.1_Plotting the Heatmaps_Rank_vs_Rank_Top3UID_Jungler_and_Utility(Support).py
│
├── 07_enriching_event_files/
│ └── 8.1_Enriching_kills_events_files.py
│
├── 08_Validation/
│ ├── 9.1_Completeness_and_Schema Check.py
│ ├── 9.2_MissingInvalid Values_and_Duplicates.py
│ └── 9.3_Derived Metrics_and_Role Assignment.py
│
├── Glossary/
│ ├── Events Data Glossary/
│ │ ├── Building Kill_Glossary.csv
│ │ ├── Champion Kill_Glossary.csv
│ │ ├── Champion Kill_victimDamageDealt_and_Received_Glossary.csv
│ │ ├── Champion_Special_Kill_Glossary.csv
│ │ └── Elite_Monster_Kill_Glossary.csv
│ ├── Enriched Master Match Resume_Glossary.csv
│ └── Enriched Master Match Timeline_Glossary.csv
│
├── README.md
├── requirements.txt
└── .gitignore
```

## Pipeline Overview

The scripts must be run strictly in the following order:

| Step | Script | Description |
|------|--------|-------------|
| 1 | `00_preprocessing/0_...` | Utility script to count rows in any CSV file |
| 2 | `00_preprocessing/1_...` | Removes matches with fewer than 10 player rows |
| 3 | `01_rank_assignment/2_...` | Filters matches to those with at least 3 players with valid rank data per match |
| 4 | `01_rank_assignment/3_...` | Assigns deterministic rank, encodes champion composition unique identifiers, and computes team-level average scores |
| 5 | `02_composition/4.1_...` | Groups compositions by rank and counts wins and losses per unique identifier |
| 6 | `03_feature_extraction/4.2_...` | Computes average vision, communication, movement, rotation, and map pressure scores per composition per rank per outcome |
| 7 | `03_feature_extraction/4.3_...` | Joins rank-level composition averages back onto the master file per team block |
| 8 | `04_analysis/5.1_...` | Generates top 10 winning composition plots per rank |
| 9 | `04_analysis/5.2_...` | Generates top 10 losing composition plots per rank |
| 10 | `04_analysis/5.3_...` | Generates top 5 win versus loss side-by-side comparison plots per rank |
| 11 | `04_analysis/5.4_...` | Generates formatted Excel tables of top 5 unique identifier average scores per rank |
| 12 | `05_spatial_join/6_...` | Joins per-minute timeline positional data with the master file |
| 13 | `06_heatmaps/7.1_...` | Generates balanced rank-versus-rank spatial heatmaps for Jungle and Utility roles |
| 14 | `07_enriching_event_files/8.1_...` | Enriches kills event files with ranks, unique identifiers, behaviour metrics, and match duration from the enriched master resume file |
| 15 | `08_Validation/9.1_...` | Verifies that each dataset file has the expected number of rows/columns and contains all required identity and derived columns |
| 16 | `08_Validation/9.2_...` |  Scans all files for missing/null values in identity columns, string-based NA literals, out-of-range domain values, and true duplicate rows |
| 17 | `08_Validation/9.3_...` |  Cross-checks derived fields in the Timeline and Kills Events files against the Resume file to confirm correct role and identifier |

---

## Data Availability

The dataset files are not stored in this repository due
to size constraints. All data files are publicly available
on Zenodo:

> **Title:** League of Legends Ranked Match Dataset 
> **DOI:** https://doi.org/10.5281/zenodo.20429836

The Zenodo deposit contains two zipped folders:

[Final Output Data](https://zenodo.org/api/records/20429836/draft/files/LoL%20Final%20Output%20Datasets.zip/content) includes the final output files, which are generated as a result of the complete data processing pipeline presented in this work using the codes of this Git repository.  

Whether on the other end, [LoL Base and Enriched Data](https://zenodo.org/api/records/20429836/draft/files/LoL%20Step%20Wise%20Processed%20Datasets.zip/content) contains input datasets and step-by-step all data processed in the subfolders. 

To use this code, download the data files from Zenodo
and place them in the correct input paths as specified
at the top of each script before running.

---

## Requirements

Python 3.11

### Dependencies
> os
> pandas
> numpy
> matplotlib
> math
> time
> collections
> scipy
> gaussian_kde
> importlib
> openpyxl
> xlsxwriter


---

## How to Run

1. Download the dataset files from Zenodo (DOI above)
2. Place the data files in the input paths specified
   at the top of each script
3. Install dependencies in your PyCharm environment
4. Run scripts in the order listed in the
   Pipeline Overview table above

Each script reads from the output of the previous step.
Do not run scripts out of order.

---

## Script Descriptions

### 00_preprocessing

**`0_Filter_Counting The Number of Rows.py`**
A utility script that reads any CSV file and prints the
total number of rows. Used for quick verification of
file sizes at any stage of the pipeline. The input file
path is configured directly inside the script.

**`1_Filter_Removing_The_matchId_having_less_than_10_rows.py`**
Reads the raw Master Match Resume file and removes any
match that does not have exactly 10 player rows, ensuring
every retained match has complete data for both teams of
five players. Saves a log file listing all removed match
identifiers and their row counts.
Output of this step is saved in the file:
**`1_Filter_1/Masterfile_Match_Resume_withPingVisionMovementRank_Filtered.csv`**

> The raw kills event CSV files used in later stages are
> stored in a subfolder named **Kills Events Data** within
> the same input data directory used by this preprocessing
> stage.

---

### 01_rank_assignment

**`2_Filtering_Out_The_Matches_Having_Less_Than_Three_Ranks_Per_Match.py`**
Processes the Master Match Resume file in blocks of 10
rows and retains only those matches where the combined
total of players across both teams with valid rank, level,
and adjusted points data is at least 3. Saves retained
matches as a CSV and their row ranges as a text file.
Output of this step is saved in the file:
**`2_Filter_1/Matches_with_at_least_3_ranks_per_match.csv`**

**`3_Rank_Composition_and_Team_Level_Average_Scores_Assignment.py`**
Performs three operations in sequence on each team block
of 10 rows in the Master Match Resume file:

- **Rank assignment:** Assigns a single deterministic rank
  to each match using the most frequent rank across all
  players, with ties broken first by division strength
  (Division I preferred over II, III, and IV) and then
  by the highest adjusted points value among tied players.

- **Unique identifier encoding:** Encodes each team's
  champion composition as an alphabetically sorted string
  of two-letter champion type abbreviations (for example,
  CtFtMgMnSr for a Controller, Fighter, Mage, Marksman,
  and Slayer composition). Alphabetical sorting ensures
  the identifier is consistent regardless of pick order.

- **Team average score computation:** Computes the mean
  value of all five performance metrics across the five
  players in each team block and broadcasts the result
  across all five rows of that team.
Output of this step is saved in the file:
**`3_Filter_1/MasterFile_Match_Resume_with_Assigned_Ranks_and_Team_Averages_Filled.csv`**

---

### 02_composition

**`4.1_Filter_RankWise_win_Loss_Compositions.py`**
Groups all team compositions in the Master Match Resume
file by assigned rank and counts the number of wins and
losses for each unique identifier. Builds the unique
identifier by alphabetically sorting champion type
abbreviations for each team. Saves one CSV file per rank
containing all composition win and loss frequencies,
forming the input for all downstream analysis scripts.
Output of this step is saved in the file:
**`4_Filter_1_RankWise_ALL_Compositions_WinLoss/xxx_ALL_compositions_win_loss.csv`** (has the rank name at the place of xxx)

---

### 03_feature_extraction

**`4.2_Composition_Level_Score_Averages.py`**
For each composition per rank per outcome, computes the
average of team-level averages for all five performance
metrics: Composite Vision Score, Ping Score, Total
Movement, Rotation Score, and Split Score. Saves one
CSV per rank with win and loss average columns side by
side, sorted by win frequency in descending order.
Output of this step is saved in the file:
**`4_Filter_2_Composition_With_Average_Scores/xxx_composition_score_averages.csv`** (has the rank name at the place of xxx) 

**`4.3_Assign_Rank_Level_Average_Scores_to_Master_File.py`**
Joins the rank-level composition average scores back onto
the Master Match Resume file, writing tier-level average
score columns separately for winning and losing teams.
Each team block receives only the columns corresponding
to its outcome, leaving the opposing suffix columns as
null, enabling direct win versus loss benchmark
comparison within the Master Match Resume file.
Output of this step is saved in the file:
**`3_Filter_1/MasterFile_Match_Resume_Updated_with_Rank_Level_Average_Scores_Filled.csv`**

---

### 04_analysis

**`5.1_Drawing Champion Composition_winning.py`**
For each rank, identifies the top 10 winning compositions
by win count and produces three output figures:
a stacked champion type bar chart showing composition
counts, an absolute win rate chart, and a win share
distribution chart showing each composition's percentage
of total wins.
Output of this step is saved in the folder:
**`5.1_Drawing_Champion_Composition_Win`**

**`5.2_Drawing Champion Composition_Losing.py`**
Same as 5.1 but for the top 10 losing compositions,
producing stacked champion type bar, absolute loss rate,
and loss share distribution charts per rank.
Output of this step is saved in the folder:
**`5.2_Drawing_Champion_Composition_Loss`**

**`5.3_Drawing Champion Composition_win vs lose.py`**
Combines the top 5 winning and top 5 losing compositions
per rank into a single side-by-side grouped bar chart.
Match counts and win or loss percentages are annotated
inside each bar, providing a direct visual comparison of
the most frequently winning and losing compositions.
Output of this step is saved in the folder:
**`5.3_Drawing Champion Composition_Winning_vs_Losing_+_percentages`**

**`5.4_Drawing_Tables_Avg_of_Averages.py`**
Generates a formatted Excel workbook with one worksheet
per rank. Each sheet contains a table of the top 5
unique identifiers showing win and loss match counts
alongside average and percentage values for all five
performance metrics for both winning and losing teams.
Values in red indicate the most pronounced win versus
loss differences.
Output of this step is saved in the folder:
**`5.4_Drawing_Ranked_Tables_of_UID_Wise_Average_Scores`**


---

### 05_spatial_join

**`6_Assigning_Ranks_Compositions_and_Average_Scores_to_Timeline_Data.py`**
Joins the Master Timeline file with the Master Match
Resume file using a chunked merge strategy to handle
large file sizes efficiently. Filters joined rows to
retain only those with valid rank and score data.
Propagates team-level columns from the Master Match
Resume file using an anchor correction step based on
participant identifier, where participant identifier 1
serves as the Team 1 anchor and participant identifier 6
serves as the Team 2 anchor, ensuring all rows in each
team block of the Master Timeline file carry consistent
team-level values.
Output of this step is saved in the file:
**`6_Join/Masterfile_MatchTimeline_Enriched_With_Ranks_UID_and_Average_Scores.csv`**

---

### 06_heatmaps

**`7.1_Plotting the Heatmaps_Rank_vs_Rank_Top3UID_Jungler_and_Utility(Support).py`**
Generates kernel density estimation spatial heatmaps
comparing player positioning across rank pairs for the
Jungle and Utility roles separately, using the enriched
Master Timeline file as input. Covers three rank pairs:
A balanced number of matches of Challenger versus Gold, 
Master versus Emerald, and Grandmaster versus Platinum. 
For each pair and each of
the top 3 unique identifiers, produces winner density,
loser density, and difference maps across early (0 to 10
minutes), mid (11 to 20 minutes), and late (21 or more
minutes) game phases. Difference maps use a fixed
normalisation scale of negative 0.64 to positive 0.64
to support direct cross-rank comparison.
Output of this step is saved in the folder:
**`7_Heatmaps_RankComparison`**

---

### 07_enriching_event_files

**`8.1_Enriching_kills_events_files.py`**
Enriches each of the six kill event CSV files from the
Kills Events Data folder with contextual information from
the Master Match Resume file. Only events whose match 
identifier and participant identifier have a corresponding 
entry in the Master Match Resume file are retained in the 
output; events from matches that did not pass the earlier 
filtering pipeline are discarded, which results in a 
significant reduction in file size. For each event file, the
script performs a chunked merge using match identifier
and participant identifier (or killer identifier where
available) to join assigned rank, champion type, unique
identifier, all five behaviour metrics (Composite Vision
Score, Ping Score, Total Movement, Rotation Score, Split
Score), and match duration onto each event row. Match
duration is reordered as the first column in the output
for convenience. Enriched files are saved to a dedicated
output folder, enabling event-level analyses that are
stratified by rank and composition without requiring
re-merging from the Master Match Resume file.
Output of this step is saved in the folder:
**`8_Kills Events Data Enriched`**

---

### 08_validation

**`9.1_Completeness_and_Schema Check.py`**
Verifies that the Master Match Resume, Master Timeline, and all six Kills Events files match their expected row and column counts and contain every required identity and derived column. Processes the Timeline file in chunks to determine its shape without loading the entire file into memory. Writes a pass/warning/issue summary to a dedicated report file.
Output of this step is saved in the folder:
**`9_Validation_Reports`**


**`9.2_MissingInvalid Values_and_Duplicates.py`**
Scans the Master Match Resume, Master Timeline, and all six Kills Events files for missing values in identity columns, string-based NA literals (for example "NA", "null", "n/a"), out-of-range values in key numeric fields (participant identifier, killer identifier, victim identifier, game duration, timestamp, time), and fully duplicated rows. Reports affected match and participant identifiers for every flagged issue. Processes the Timeline file in chunks to keep memory usage low.
Output of this step is saved in the folder:
**`9_Validation_Reports`**

**`9.3_Derived Metrics_and_Role Assignment.py`**
Cross-checks derived fields, specifically champion type, assigned rank, unique identifier, and single-value win indicator, in the Master Timeline and Kills Events files against the Master Match Resume file, using a sampled join on match and participant identifiers. Reports the count and location of any mismatched values, confirming that role assignments and derived identifiers remain consistent across all files.
Output of this step is saved in the folder:
**`9_Validation_Reports`**

---

## Glossary

The `Glossary/` folder contains field-level descriptions for all output files produced by this pipeline. These descriptions are provided as CSV files for machine readability and are also published as part of the dataset documentation on Zenodo.

| File | Description |
|------|-------------|
| `Enriched Master Match Resume_Glossary.csv` | Field descriptions for all columns in the enriched match resume master file |
| `Enriched Master Match Timeline_Glossary.csv` | Field descriptions for all columns in the enriched match timeline master file |
| `Events Data Glossary/Building Kill_Glossary.csv` | Field descriptions for the building kill event file |
| `Events Data Glossary/Champion Kill_Glossary.csv` | Field descriptions for the champion kill event file |
| `Events Data Glossary/Champion Kill_victimDamageDealt_and_Received_Glossary.csv` | Field descriptions for the victim damage dealt and received event files |
| `Events Data Glossary/Champion_Special_Kill_Glossary.csv` | Field descriptions for the champion special kill event file |
| `Events Data Glossary/Elite_Monster_Kill_Glossary.csv` | Field descriptions for the elite monster kill event file |

Each glossary file contains two columns: the field name and a plain-language description of its content, data type, and any relevant value encodings. Users are advised to consult the relevant glossary file before working with any output dataset.

---

## Citation

If you use this code or dataset in your research,
please cite both the paper and the dataset:

**Paper:**
[paper citation]

**Dataset:**
> **Title:** League of Legends Ranked Match Dataset 
> **DOI:** https://doi.org/10.5281/zenodo.20429836

---

## License

- Code: MIT License
- Data: CC BY 4.0 (see Zenodo deposit)

---

## Contact

For questions regarding the code or dataset, please
contact: [bilal.majeed@ul.ie](mailto:bilal.majeed@ul.ie) or [bilalmajeedrehmani@gmail.com](mailto:bilalmajeedrehmani@gmail.com)
