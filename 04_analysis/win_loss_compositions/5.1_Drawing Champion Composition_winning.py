
import os
import re
import pandas as pd
import matplotlib.pyplot as plt
import math

INPUT_DIR  = "../../4_Filter_1_RankWise_ALL_Compositions_WinLoss"  # win_loss CSVs
OUTPUT_DIR = "../../5.1_Drawing_Champion_Composition_Win"
TOP_K      = 10
os.makedirs(OUTPUT_DIR, exist_ok=True)

COLOR_MAP = {
    'Controller' : '#7fc97f',
    'Fighter'    : '#beaed4',
    'Mage'       : '#fdc086',
    'Marksman'   : '#ffff99',
    'Slayer'     : '#386cb0',
    'Specialist' : '#f0027f',
    'Tank'       : '#bf5b17',
}

UID_SHORT = {
    "ChampionType_Controller" : "Ct",
    "ChampionType_Fighter"    : "Ft",
    "ChampionType_Mage"       : "Mg",
    "ChampionType_Marksman"   : "Mn",
    "ChampionType_Slayer"     : "Sr",
    "ChampionType_Specialist" : "St",
    "ChampionType_Tank"       : "Tk",
}


def infer_rank_from_filename(fname):
    base = os.path.splitext(os.path.basename(fname))[0]
    m = re.search(
        r'(iron|bronze|silver|gold|platinum|emerald|diamond|master|grandmaster|challenger)',
        base, re.IGNORECASE)
    return m.group(1).capitalize() if m else base


def generate_uid_from_champions(row):
    parts = []
    for col, short in UID_SHORT.items():
        try:
            val = int(row.get(col, 0))
        except (ValueError, TypeError):
            val = 0
        parts.extend([short] * val)
    return ''.join(parts)


def make_comp_labels(df):
    df = df.reset_index(drop=True)
    if 'Unique_Identifier' in df.columns:
        uids = df['Unique_Identifier'].astype(str).fillna("").tolist()
    else:
        uids = [generate_uid_from_champions(row) for _, row in df.iterrows()]
    return pd.Series([f"Comp {i+1}\n{uids[i]}" for i in range(len(df))])



# Plot 1 — Stacked top 10 champion composition

def plot_stacked_compositions(rank_name, df_sorted, champion_cols, count_col, out_dir):
    df_sorted = df_sorted.copy()
    df_sorted['CompLabel'] = make_comp_labels(df_sorted)

    fig, ax = plt.subplots(figsize=(13, 7))
    bottom = [0] * len(df_sorted)

    for col in champion_cols:
        label = col.replace("ChampionType_", "")
        color = COLOR_MAP.get(label, '#999999')
        ax.bar(df_sorted['CompLabel'], df_sorted[col], bottom=bottom, label=label, color=color)
        bottom = [a + b for a, b in zip(bottom, df_sorted[col])]

    ymax = max(bottom) if bottom else 5
    for i, row in df_sorted.iterrows():
        ax.text(i, ymax + 0.25,
                f"n={int(row['Win'])}",
                ha='center', fontsize=9, fontweight='bold')

    ax.set_title(f"Top {len(df_sorted)} Compositions — Win ({rank_name})", fontsize=16, weight='bold')
    ax.set_ylabel("Number of Champions", fontsize=12)
    ax.set_ylim(0, max(ymax * 1.25, 6))
    ax.legend(title="Champion Types", bbox_to_anchor=(1.02, 1), loc='upper left')
    plt.xticks(rotation=0, ha='center', fontsize=9)
    plt.tight_layout()

    fig.text(0.98, 0.1,
             f"Total Matches: {df_sorted[count_col].sum():,}",
             ha='right', va='bottom', fontsize=10, color='black')

    out_path = os.path.join(out_dir, f"{rank_name}_composition.png")
    fig.savefig(out_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    return out_path


# Plot 2 — Absolute Win Rate

def plot_absolute_winrate(rank_name, df_sorted, count_col, out_dir):
    df_sorted = df_sorted.copy()

    if 'Absolute Win Rate (%)' not in df_sorted.columns:
        print(f"{rank_name}: Missing 'Absolute Win Rate (%)' — skipping win rate plot.")
        return None

    df_sorted['CompLabel'] = make_comp_labels(df_sorted)

    fig, ax = plt.subplots(figsize=(11, 6))
    bars = ax.bar(df_sorted['CompLabel'], df_sorted['Absolute Win Rate (%)'], color='#2ca02c')

    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2.,
                height + 0.5, f'{height:.1f}%',
                ha='center', va='bottom', fontsize=9)

    win_rate_max = df_sorted['Absolute Win Rate (%)'].max()
    y_max = min(100, math.ceil(win_rate_max + 5)) if not pd.isna(win_rate_max) else 100

    ax.set_title(f"Absolute Win Rates ({rank_name})", fontsize=14, weight='bold')
    ax.set_ylabel("Win Rate (%)", fontsize=12)
    ax.set_ylim(0, y_max)
    plt.xticks(rotation=45)
    plt.tight_layout()

    out_path = os.path.join(out_dir, f"{rank_name}_winrate.png")
    fig.savefig(out_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    return out_path


# Plot 3 — Win Share

def plot_win_share(rank_name, df_sorted, count_col, out_dir):
    df_sorted = df_sorted.copy()
    df_sorted['CompLabel']     = make_comp_labels(df_sorted)
    df_sorted['Win Share (%)'] = (df_sorted[count_col] / df_sorted[count_col].sum()) * 100

    fig, ax = plt.subplots(figsize=(11, 6))
    bars = ax.bar(df_sorted['CompLabel'], df_sorted['Win Share (%)'], color='#9467bd')

    for i, v in enumerate(df_sorted['Win Share (%)']):
        ax.text(i, v + 0.3, f"{v:.1f}%", ha='center', fontsize=10)

    ax.set_title(f"Win Share Distribution ({rank_name})", fontsize=14, weight='bold')
    ax.set_ylabel("Share of Total Wins (%)", fontsize=12)
    ax.set_ylim(0, max(df_sorted['Win Share (%)'].max() * 1.2, 5))
    plt.xticks(rotation=0, ha='center', fontsize=9)
    plt.tight_layout()

    out_path = os.path.join(out_dir, f"{rank_name}_winshare.png")
    fig.savefig(out_path, dpi=200, bbox_inches='tight')
    plt.close(fig)
    return out_path



# Main
def main():
    csv_files = [f for f in os.listdir(INPUT_DIR) if f.lower().endswith(".csv")]
    if not csv_files:
        print(f"No CSV files found in {INPUT_DIR}")
        return

    created = []
    for csv_name in csv_files:
        csv_path = os.path.join(INPUT_DIR, csv_name)
        try:
            df = pd.read_csv(csv_path)

            champion_cols = [c for c in df.columns if c.startswith("ChampionType_")]
            if not champion_cols:
                print(f"{csv_name}: No ChampionType_ columns — skipping")
                continue

            # Ensure Win, Loss, Total exist
            for col in ['Win', 'Loss']:
                if col not in df.columns:
                    raise ValueError(f"Missing required column: '{col}'")
            if 'Total' not in df.columns:
                df['Total'] = df['Win'] + df['Loss']

            # count_col is Win (top compositions = most wins)
            count_col = 'Win'

            # Absolute Win Rate = Win / Total * 100
            df['Absolute Win Rate (%)'] = (df['Win'] / df['Total'] * 100).round(1)

            # Sort by Wins, take top K
            df_sorted = df.sort_values(count_col, ascending=False).head(TOP_K).reset_index(drop=True)

            # Ensure numeric champion columns
            for col in champion_cols:
                df_sorted[col] = pd.to_numeric(df_sorted[col], errors='coerce').fillna(0).astype(int)

            rank_name = infer_rank_from_filename(csv_name)

            p1 = plot_stacked_compositions(rank_name, df_sorted, champion_cols, count_col, OUTPUT_DIR)
            p2 = plot_absolute_winrate(rank_name, df_sorted, count_col, OUTPUT_DIR)
            p3 = plot_win_share(rank_name, df_sorted, count_col, OUTPUT_DIR)

            created.append((rank_name, [p1, p2, p3]))
            print(f"{rank_name}: saved 3 plots")

        except Exception as e:
            import traceback
            print(f"Failed for {csv_name}: {e}")
            traceback.print_exc()

    print(f"\nCreated plots for {len(created)} ranks.")
    for t, paths in created:
        print(f" - {t}:")
        for p in paths:
            if p:
                print(f"    {p}")


if __name__ == "__main__":
    main()
