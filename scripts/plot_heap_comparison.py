import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import re
from pathlib import Path

HOME = Path.home() / "gc-benchmark"

configs = {
    "512MB": (HOME / "jmeter/results_512m", HOME / "gc_logs_512m"),
    "2GB":   (HOME / "jmeter/results",      HOME / "gc_logs"),
    "4GB":   (HOME / "jmeter/results_4g",   HOME / "gc_logs_4g"),
}

gc_pause_patterns = {
    'g1':         r'Pause (?:Young|Mixed|Full).*?(\d+[,\.]\d+)ms',
    'parallel':   r'Pause (?:Young|Full).*?(\d+[,\.]\d+)ms',
    'serial':     r'Pause (?:Young|Full).*?(\d+[,\.]\d+)ms',
    'zgc':        r'Pause (?:Mark Start|Mark End|Relocate Start).*?(\d+[,\.]\d+)ms',
    'shenandoah': r'Pause (?:Init Mark|Final Mark|Init Update Refs|Final Update Refs).*?(\d+[,\.]\d+)ms',
}

def parse_ms(s):
    return float(s.replace(',', '.'))

def load_data(results_dir, logs_dir):
    rows = {}
    for csv_file in sorted(results_dir.glob("results_*.csv")):
        gc_name = csv_file.stem.replace("results_", "")
        if gc_name == 'zgc_gen':
            continue
        try:
            df = pd.read_csv(csv_file)
            df = df[df['success'] == True]
            e = df['elapsed']
            rows[gc_name] = {
                'rps': len(df)/300,
                'p99': e.quantile(0.99),
                'p999': e.quantile(0.999),
            }
        except:
            pass

    pauses = {}
    for log_file in sorted(logs_dir.glob("gc_*.log")):
        gc_name = log_file.stem.replace("gc_", "")
        pattern = gc_pause_patterns.get(gc_name, r'Pause.*?(\d+[,\.]\d+)ms')
        vals = []
        try:
            with open(log_file) as f:
                for line in f:
                    m = re.search(pattern, line)
                    if m:
                        vals.append(parse_ms(m.group(1)))
        except:
            pass
        pauses[gc_name] = np.array(vals) if vals else np.array([0.0])
    return rows, pauses

# Загружаем все данные
all_data = {}
for label, (rdir, ldir) in configs.items():
    all_data[label] = load_data(rdir, ldir)

GCS = ['g1', 'parallel', 'zgc', 'shenandoah', 'serial']
GC_LABELS = ['G1', 'Parallel', 'ZGC', 'Shenandoah', 'Serial']
HEAPS = ['512MB', '2GB', '4GB']
COLORS = {'512MB': '#64B5F6', '2GB': '#1976D2', '4GB': '#0D47A1'}

fig, axes = plt.subplots(2, 3, figsize=(16, 10))
fig.suptitle('Java GC Performance vs Heap Size\nSpring Boot Web App, JDK 21, 20 threads, 300s',
             fontsize=13, fontweight='bold')

x = np.arange(len(GCS))
w = 0.25
offsets = [-w, 0, w]

# --- Row 1: Throughput, p99, p999 ---
metrics = [('rps', 'Throughput (req/s)', 'Requests/second'),
           ('p99', 'p99 Latency (ms)', 'Latency (ms)'),
           ('p999', 'p999 Latency (ms)', 'Latency (ms)')]

for col, (metric, title, ylabel) in enumerate(metrics):
    ax = axes[0, col]
    for i, (heap, offset) in enumerate(zip(HEAPS, offsets)):
        rows, _ = all_data[heap]
        vals = [rows.get(gc, {}).get(metric, 0) for gc in GCS]
        bars = ax.bar(x + offset, vals, w, label=heap, color=COLORS[heap],
                      edgecolor='white', linewidth=0.5)
        if col == 0:  # только для throughput показываем цифры
            for bar, val in zip(bars, vals):
                if val > 0:
                    ax.text(bar.get_x() + bar.get_width()/2,
                            bar.get_height() + 2,
                            f'{val:.0f}', ha='center', va='bottom',
                            fontsize=6, rotation=90)
    ax.set_title(title, fontweight='bold')
    ax.set_ylabel(ylabel)
    ax.set_xticks(x)
    ax.set_xticklabels(GC_LABELS)
    ax.legend(fontsize=8)
    ax.grid(axis='y', alpha=0.3)

# --- Row 2: Max GC pause, p99 GC pause, heatmap ---
# Max GC pause
ax = axes[1, 0]
for i, (heap, offset) in enumerate(zip(HEAPS, offsets)):
    _, pauses = all_data[heap]
    vals = [pauses.get(gc, np.array([0])).max() for gc in GCS]
    bars = ax.bar(x + offset, vals, w, label=heap, color=COLORS[heap],
                  edgecolor='white', linewidth=0.5)
ax.set_title('Max GC Pause (ms)', fontweight='bold')
ax.set_ylabel('Pause (ms)')
ax.set_xticks(x)
ax.set_xticklabels(GC_LABELS)
ax.legend(fontsize=8)
ax.grid(axis='y', alpha=0.3)
ax.axhline(y=10, color='red', linestyle='--', alpha=0.6, label='10ms SLA')

# p99 GC pause
ax = axes[1, 1]
for i, (heap, offset) in enumerate(zip(HEAPS, offsets)):
    _, pauses = all_data[heap]
    vals = [np.percentile(pauses.get(gc, np.array([0])), 99) for gc in GCS]
    ax.bar(x + offset, vals, w, label=heap, color=COLORS[heap],
           edgecolor='white', linewidth=0.5)
ax.set_title('p99 GC Pause (ms)', fontweight='bold')
ax.set_ylabel('Pause (ms)')
ax.set_xticks(x)
ax.set_xticklabels(GC_LABELS)
ax.legend(fontsize=8)
ax.grid(axis='y', alpha=0.3)

# Heatmap: p99 latency по GC x Heap
ax = axes[1, 2]
matrix = []
for gc in GCS:
    row = []
    for heap in HEAPS:
        rows, _ = all_data[heap]
        row.append(rows.get(gc, {}).get('p99', 0))
    matrix.append(row)
matrix = np.array(matrix)

im = ax.imshow(matrix, cmap='RdYlGn_r', aspect='auto')
ax.set_xticks(range(len(HEAPS)))
ax.set_xticklabels(HEAPS)
ax.set_yticks(range(len(GCS)))
ax.set_yticklabels(GC_LABELS)
ax.set_title('p99 Latency Heatmap (ms)\n(green=better)', fontweight='bold')
plt.colorbar(im, ax=ax, shrink=0.8)
for i in range(len(GCS)):
    for j in range(len(HEAPS)):
        ax.text(j, i, f'{matrix[i,j]:.0f}ms',
                ha='center', va='center',
                fontsize=11, fontweight='bold',
                color='white' if matrix[i,j] > 13 else 'black')

plt.tight_layout()
out = HOME / "jmeter/results/gc_heap_comparison.png"
plt.savefig(out, dpi=150, bbox_inches='tight')
print(f"Saved: {out}")
plt.close()
