
import os
import pandas as pd
import matplotlib.pyplot as plt

input_folder  = "../../4_Filter_1_RankWise_ALL_Compositions_WinLoss"
output_folder = "../../5.3_Drawing Champion Composition_Winning_vs_Losing_+_percentages"
os.makedirs(output_folder, exist_ok=True)

plt.style.use('ggplot')

for filename in os.listdir(input_folder):
    if not filename.endswith(".csv"):
        continue

    filepath = os.path.join(input_folder, filename)
    df = pd.read_csv(filepath)

    # Ensure Win, Loss, Total columns exist
    for col in ['Win', 'Loss']:
        if col not in df.columns:
            print(f"{filename}: Missing '{col}' column — skipping")
            continue
    if 'Total' not in df.columns:
        df['Total'] = df['Win'] + df['Loss']

    # Top 5 by Wins and Top 5 by Losses
    top_wins   = df.sort_values(by='Win',  ascending=False).head(5)
    top_losses = df.sort_values(by='Loss', ascending=False).head(5)

    # Combine unique compositions from both (deduplicate on Unique_Identifier)
    combined = (
        pd.concat([top_wins, top_losses])
        .drop_duplicates(subset='Unique_Identifier')
        .reset_index(drop=True)
    )

    # Build x-axis labels: "Comp N\nUID"
    compositions = pd.Series([
        f"Comp {i+1}\n{row['Unique_Identifier']}"
        for i, (_, row) in enumerate(combined.iterrows())
    ])

    wins   = combined['Win']
    losses = combined['Loss']

    win_percentages  = [w / (w + l) * 100 if (w + l) > 0 else 0 for w, l in zip(wins, losses)]
    lose_percentages = [l / (w + l) * 100 if (w + l) > 0 else 0 for w, l in zip(wins, losses)]

    bar_width = 0.4
    x = range(len(compositions))

    fig, ax = plt.subplots(figsize=(14, 7))

    win_bars  = ax.bar([i - bar_width / 2 for i in x], wins,   width=bar_width, label='Wins',   color='#4CAF50')
    loss_bars = ax.bar([i + bar_width / 2 for i in x], losses, width=bar_width, label='Losses', color='#F44336')

    ax.set_title(
        f"Top 5 Wins vs Top 5 Losses – {filename.replace('_', ' ').replace('.csv', '')}",
        fontsize=14, fontweight='bold'
    )
    ax.set_xlabel("Team Composition", fontsize=12)
    ax.set_ylabel("Number of Matches", fontsize=12)
    ax.set_xticks(list(x))
    ax.set_xticklabels(compositions, rotation=0, ha='center', fontsize=9)
    ax.legend(title="Match Outcome", title_fontsize=11, fontsize=10, loc='upper right')

    # Annotate values and percentages inside bars
    for bar, percentage in zip(win_bars, win_percentages):
        height = bar.get_height()
        if height > 0:
            cx = bar.get_x() + bar.get_width() / 2
            cy = height / 2
            ax.annotate(f'{int(height)}',
                        xy=(cx, cy + height * 0.15),
                        ha='center', va='center',
                        color='white', fontsize=9, fontweight='bold')
            ax.annotate(f'{percentage:.1f}%',
                        xy=(cx, cy - height * 0.15),
                        ha='center', va='center',
                        color='white', fontsize=9, fontweight='bold')

    for bar, percentage in zip(loss_bars, lose_percentages):
        height = bar.get_height()
        if height > 0:
            cx = bar.get_x() + bar.get_width() / 2
            cy = height / 2
            ax.annotate(f'{int(height)}',
                        xy=(cx, cy + height * 0.15),
                        ha='center', va='center',
                        color='white', fontsize=9, fontweight='bold')
            ax.annotate(f'{percentage:.1f}%',
                        xy=(cx, cy - height * 0.15),
                        ha='center', va='center',
                        color='white', fontsize=9, fontweight='bold')

    plt.tight_layout()

    output_path = os.path.join(output_folder, filename.replace(".csv", "_top5_win_loss.png"))
    plt.savefig(output_path, dpi=300)
    plt.close()
    print(f"✅ Saved: {output_path}")

print(f"\nAll top 5 win/loss plots saved to: {output_folder}")
