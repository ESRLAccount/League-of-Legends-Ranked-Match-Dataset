# League of Legends Ranked Match Dataset — Code Repository

## Overview

This repository contains the full preprocessing pipeline,
feature extraction scripts, composition analysis, and
spatial heatmap generation code for the League of Legends
ranked match dataset described in:

> [Paper Title]. Scientific Data, [Year]. DOI: [Paper DOI]

The dataset files are deposited separately on Zenodo:

> [Dataset Title]. Zenodo. DOI: [Zenodo DOI]

---

## Repository Structure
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
├── README.md
├── requirements.txt
└── .gitignore



---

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
| 13 | `06_heatmaps/7.1_...` | Generates rank-versus-rank spatial heatmaps for Jungle and Utility roles |

---

## Data Availability

The dataset files are not stored in this repository due
to size constraints. All data files are publicly available
on Zenodo:

**DOI:** https://doi.org/[YOUR ZENODO DOI]

The Zenodo deposit contains the following files:

| File | Description |
|------|-------------|
| Master file | 56,398 rank-assigned matches, 10 rows per match, 142 columns including player identifiers, champion types, unique identifiers, performance scores, and match outcomes |
| Timeline file | Per-minute player positions and lane assignments across match duration with X-Y map coordinates |
| Event files (x6) | Timestamped champion kills, building kills, elite monster kills, special kills, and associated damage records with X-Y coordinates |
| Composition aggregation files (x9) | One CSV per rank containing win and loss counts and average performance metric values per unique identifier |
| Heatmap figures | Rank-versus-rank spatial positioning heatmaps for Jungle and Utility roles across early, mid, and late game phases of Challenger vs Gold, Grandmaster vs Platinum, and Master vs Emerald|
| Analysis figures | Win and loss composition charts and win-versus-loss comparison plots per rank |

To use this code, download the data files from Zenodo
and place them in the correct input paths as specified
at the top of each script before running.

---

## Requirements

Python 3.11

Install all dependencies using:
pip install -r requirements.txt

### Dependencies
pandas
numpy
matplotlib
scipy
openpyxl
xlsxwriter


---

## How to Run

1. Download the dataset files from Zenodo (DOI above)
2. Place the data files in the input paths specified
   at the top of each script
3. Install dependencies: `pip install -r requirements.txt`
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
Reads the raw master file and removes any match that does
not have exactly 10 player rows, ensuring every retained
match has complete data for both teams of five players.
Saves a log file listing all removed match identifiers
and their row counts.

---

### 01_rank_assignment

**`2_Filtering_Out_The_Matches_Having_Less_Than_Three_Ranks_Per_Match.py`**
Processes matches in blocks of 10 rows and retains only
those where the combined total of players across both
teams with valid rank, level, and adjusted points data
is at least 3. Saves retained matches as a CSV and their
row ranges as a text file.

**`3_Rank_Composition_and_Team_Level_Average_Scores_Assignment.py`**
Performs three operations in sequence on each team block
of 10 rows:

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

---

### 02_composition

**`4.1_Filter_RankWise_win_Loss_Compositions.py`**
Groups all team compositions by assigned rank and counts
the number of wins and losses for each unique identifier.
Builds the unique identifier by alphabetically sorting
champion type abbreviations for each team. Saves one CSV
file per rank containing all composition win and loss
frequencies, forming the input for all downstream
analysis scripts.

---

### 03_feature_extraction

**`4.2_Composition_Level_Score_Averages.py`**
For each composition per rank per outcome, computes the
average of team-level averages for all five performance
metrics: Composite Vision Score, Ping Score, Total
Movement, Rotation Score, and Split Score. Saves one
CSV per rank with win and loss average columns side by
side, sorted by win frequency in descending order.

**`4.3_Assign_Rank_Level_Average_Scores_to_Master_File.py`**
Joins the rank-level composition average scores back onto
the master file, writing tier-level average score columns
separately for winning and losing teams. Each team block
receives only the columns corresponding to its outcome,
leaving the opposing suffix columns as null, enabling
direct win versus loss benchmark comparison within the
master file.

---

### 04_analysis

**`5.1_Drawing Champion Composition_winning.py`**
For each rank, identifies the top 10 winning compositions
by win count and produces three output figures:
a stacked champion type bar chart showing composition
counts, an absolute win rate chart, and a win share
distribution chart showing each composition's percentage
of total wins.

**`5.2_Drawing Champion Composition_Losing.py`**
Same as 5.1 but for the top 10 losing compositions,
producing stacked champion type bar, absolute loss rate,
and loss share distribution charts per rank.

**`5.3_Drawing Champion Composition_win vs lose.py`**
Combines the top 5 winning and top 5 losing compositions
per rank into a single side-by-side grouped bar chart.
Match counts and win or loss percentages are annotated
inside each bar, providing a direct visual comparison of
the most frequently winning and losing compositions.

**`5.4_Drawing_Tables_Avg_of_Averages.py`**
Generates a formatted Excel workbook with one worksheet
per rank. Each sheet contains a table of the top 5
unique identifiers showing win and loss match counts
alongside average and percentage values for all five
performance metrics for both winning and losing teams.
Values in red indicate the most pronounced win versus
loss differences.

---

### 05_spatial_join

**`6_Assigning_Ranks_Compositions_and_Average_Scores_to_Timeline_Data.py`**
Joins the per-minute timeline positional file with the
master file using a chunked merge strategy to handle
large file sizes efficiently. Filters joined rows to
retain only those with valid rank and score data.
Propagates team-level columns using an anchor correction
step based on participant identifier, where participant
identifier 1 serves as the Team 1 anchor and participant
identifier 6 serves as the Team 2 anchor, ensuring all
rows in each team block carry consistent team-level
values.

---

### 06_heatmaps

**`7.1_Plotting the Heatmaps_Rank_vs_Rank_Top3UID_Jungler_and_Utility(Support).py`**
Generates kernel density estimation spatial heatmaps
comparing player positioning across rank pairs for the
Jungle and Utility roles separately. Covers three rank
pairs: Challenger versus Gold, Master versus Emerald,
and Grandmaster versus Platinum. For each pair and each
of the top 3 unique identifiers, produces winner density,
loser density, and difference maps across early (0 to 10
minutes), mid (11 to 20 minutes), and late (21 or more
minutes) game phases. Difference maps use a fixed
normalisation scale of negative 0.64 to positive 0.64
to support direct cross-rank comparison.

---

## Citation

If you use this code or dataset in your research,
please cite both the paper and the dataset:

**Paper:**
[Full citation in Nature format — to be added upon publication]

**Dataset:**
[Full Zenodo citation — to be added upon deposit]

---

## License

- Code: MIT License
- Data: CC BY 4.0 (see Zenodo deposit)

---

## Contact

For questions regarding the code or dataset, please
contact: bilal.majeed@ul.ie
