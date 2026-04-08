import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import re
from pathlib import Path

RESULTS_DIR = Path.home() / "gc-benchmark/jmeter/results"
GC_LOGS_DIR = Path.home() / "gc-benchmark/gc_logs"
OUTPUT_DIR = Path.home() / "gc-benchmark/jmeter/results"

def parse_ms(s):
    return float(s.replace(',', '.'))

# Загрузка данных JMeter
results = {}
for csv_file in sorted(RESULTS_DIR.glob("results_*.csv")):
    gc_name = csv_file.stem.replace("results_", "").upper()
    df = pd.read_csv(csv_file)
    df = df[df['success'] == True]
    e = df['elapsed']
    results[gc_name] = {
        'throughput': len(df) / 300,
        'avg': e.mean(), 'p95': e.quantile(0.95),
        'p99': e.quantile(0.99), 'p999': e.quantile(0.999),
        'max': e.max()
    }

# Загрузка GC пауз
gc_pause_patterns = {
    'G1':        r'Pause (?:Young|Mixed|Full).*?(\d+[,\.]\d+)ms',
    'PARALLEL':  r'Pause (?:Young|Full).*?(\d+[,\.]\d+)ms',
    'SERIAL':    r'Pause (?:Young|Full).*?(\d+[,\.]\d+)ms',
    'ZGC':       r'Pause (?:Mark Start|Mark End|Relocate Start).*?(\d+[,\.]\d+)ms',
    'ZGC_GEN':   r'Pause (?:Mark Start|Mark End|Relocate Start).*?(\d+[,\.]\d+)ms',
    'SHENANDOAH':r'Pause (?:Init Mark|Final Mark|Init Update Refs|Final Update Refs).*?(\d+[,\.]\d+)ms',
}

pauses = {}
for log_file in sorted(GC_LOGS_DIR.glob("gc_*.log")):
    gc_name = log_file.stem.replace("gc_", "").upper()
    pattern = gc_pause_patterns.get(gc_name, r'Pause.*?(\d+[,\.]\d+)ms')
    vals = []
    with open(log_file) as f:
        for line in f:
            m = re.search(pattern, line)
            if m:
                vals.append(parse_ms(m.group(1)))
    pauses[gc_name] = np.array(vals) if vals else np.array([0.0])

# Цвета
colors = {
    'G1': '#2196F3', 'ZGC': '#4CAF50', 'ZGC_GEN': '#8BC34A',
    'PARALLEL': '#FF9800', 'SERIAL': '#F44336', 'SHENANDOAH': '#9C27B0'
}

gcs = sorted(results.keys())
clrs = [colors.get(g, '#607D8B') for g in gcs]

fig, axes = plt.subplots(2, 2, figsize=(14, 10))
fig.suptitle('Java GC Benchmark — Spring Boot Web Application\nJDK 21, 2GB heap, 20 threads, 300s', 
             fontsize=13, fontweight='bold')

# --- График 1: Throughput ---
ax1 = axes[0, 0]
vals = [results[g]['throughput'] for g in gcs]
bars = ax1.bar(gcs, vals, color=clrs, edgecolor='white', linewidth=0.5)
ax1.set_title('Throughput (req/s)', fontweight='bold')
ax1.set_ylabel('Requests/second')
for bar, val in zip(bars, vals):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
             f'{val:.0f}', ha='center', va='bottom', fontsize=9, fontweight='bold')
ax1.set_ylim(0, max(vals) * 1.2)
ax1.grid(axis='y', alpha=0.3)

# --- График 2: Latency percentiles ---
ax2 = axes[0, 1]
x = np.arange(len(gcs))
w = 0.25
p95_vals = [results[g]['p95'] for g in gcs]
p99_vals = [results[g]['p99'] for g in gcs]
p999_vals = [results[g]['p999'] for g in gcs]
ax2.bar(x - w, p95_vals, w, label='p95', color='#64B5F6')
ax2.bar(x,     p99_vals, w, label='p99', color='#1976D2')
ax2.bar(x + w, p999_vals, w, label='p999', color='#0D47A1')
ax2.set_title('Latency Percentiles (ms)', fontweight='bold')
ax2.set_ylabel('Latency (ms)')
ax2.set_xticks(x)
ax2.set_xticklabels(gcs)
ax2.legend()
ax2.grid(axis='y', alpha=0.3)

# --- График 3: GC паузы (max) ---
ax3 = axes[1, 0]
max_pauses = [pauses.get(g, np.array([0])).max() for g in gcs]
bars3 = ax3.bar(gcs, max_pauses, color=clrs, edgecolor='white')
ax3.set_title('Max GC Pause (ms)', fontweight='bold')
ax3.set_ylabel('Pause duration (ms)')
ax3.set_yscale('log')
for bar, val in zip(bars3, max_pauses):
    ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.1,
             f'{val:.2f}ms', ha='center', va='bottom', fontsize=8)
ax3.grid(axis='y', alpha=0.3)
ax3.axhline(y=10, color='red', linestyle='--', alpha=0.5, label='10ms SLA')
ax3.legend()

# --- График 4: p99 latency vs GC max pause ---
ax4 = axes[1, 1]
p99_vals2 = [results[g]['p99'] for g in gcs]
gc_p99 = [np.percentile(pauses.get(g, np.array([0])), 99) for g in gcs]
x4 = np.arange(len(gcs))
ax4.bar(x4 - 0.2, p99_vals2, 0.4, label='App p99 latency (ms)', color='#1976D2')
ax4_twin = ax4.twinx()
ax4_twin.bar(x4 + 0.2, gc_p99, 0.4, label='GC p99 pause (ms)', color='#FF7043', alpha=0.8)
ax4.set_title('App p99 Latency vs GC p99 Pause', fontweight='bold')
ax4.set_ylabel('App p99 latency (ms)', color='#1976D2')
ax4_twin.set_ylabel('GC p99 pause (ms)', color='#FF7043')
ax4.set_xticks(x4)
ax4.set_xticklabels(gcs)
lines1 = mpatches.Patch(color='#1976D2', label='App p99 (ms)')
lines2 = mpatches.Patch(color='#FF7043', label='GC p99 pause (ms)')
ax4.legend(handles=[lines1, lines2], loc='upper left', fontsize=8)
ax4.grid(axis='y', alpha=0.3)

plt.tight_layout()
output_path = OUTPUT_DIR / "gc_benchmark_results.png"
plt.savefig(output_path, dpi=150, bbox_inches='tight')
print(f"Saved: {output_path}")
plt.close()
