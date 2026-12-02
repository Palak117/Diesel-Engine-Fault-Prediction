import matplotlib.pyplot as plt
import os

def generate_forecasting_chart(output_path):
    fig, ax = plt.subplots(figsize=(7.5, 5.0), dpi=300)
    
    # Set clean light background
    fig.patch.set_facecolor('#FFFFFF')
    ax.set_facecolor('#F8FAFC')
    
    horizons = ['+1 Step\n(1 sec)', '+3 Steps\n(3 sec)', '+5 Steps\n(5 sec)', '+10 Steps\n(10 sec)']
    r2_scores = [0.9808, 0.9486, 0.9042, 0.7935]
    
    # Plot line and markers
    ax.plot(horizons, r2_scores, color='#0284C7', linewidth=3.5, marker='o', 
            markersize=12, markerfacecolor='#0EA5E9', markeredgecolor='#0284C7', markeredgewidth=2.5, zorder=4)
    
    # Add values and annotations above points
    for i, (h, val) in enumerate(zip(horizons, r2_scores)):
        y_offset = 0.022 if i != 3 else 0.030
        ax.annotate(f"R² = {val:.4f}", 
                    xy=(i, val), 
                    xytext=(i, val + y_offset),
                    ha='center', va='bottom',
                    fontsize=13, fontweight='bold', color='#0F172A',
                    bbox=dict(boxstyle='round,pad=0.35', facecolor='#E0F2FE', edgecolor='#BAE6FD', alpha=0.95),
                    zorder=5)
    
    # Axis styling
    ax.set_ylim(0.70, 1.05)
    ax.set_ylabel('Mean Test Coefficient of Determination (R²)', fontsize=12, fontweight='bold', color='#1E293B', labelpad=10)
    ax.set_title('Sensor Forecasting Fidelity vs. Prediction Horizon', fontsize=14, fontweight='bold', color='#0F172A', pad=15)
    
    # Ticks styling
    ax.tick_params(axis='x', labelsize=12, colors='#1E293B')
    ax.tick_params(axis='y', labelsize=11, colors='#475569')
    for label in ax.get_xticklabels():
        label.set_fontweight('bold')
        
    # Gridlines
    ax.grid(True, linestyle='--', alpha=0.5, color='#CBD5E1', zorder=1)
    
    # Spines
    for spine in ['top', 'right']:
        ax.spines[spine].set_visible(False)
    for spine in ['left', 'bottom']:
        ax.spines[spine].set_color('#94A3B8')
        ax.spines[spine].set_linewidth(1.2)
        
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
    print(f"Chart saved successfully to {output_path}")

if __name__ == "__main__":
    generate_forecasting_chart("forecasting_r2_chart.png")
