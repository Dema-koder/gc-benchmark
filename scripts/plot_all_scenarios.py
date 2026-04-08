import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import re
from pathlib import Path

HOME = Path.home() / "gc-benchmark"
OUTPUT = HOME / "jmeter/results"

GCS = ['g1', 'parallel', 'zgc', 'shenandoah', 'serial']
GC_LABELS = ['G1', 'Parallel', 'ZGC', 'Shenandoah', 'Serial']
COLORS = {'g1': '#2196F3', 'parallel': '#FF9800', 'zgc': '#4CAF50',
          'shenandoah': '#9C27B0', 'serial': '#F44336', 'zgc_gen': '#8BC34A'}

gc_pause_patterns = {
    'g1':         r'Pause (?:Young|Mixed|Full).*?(\d+[,\.]\d+)ms',
    'parallel':   r'Pause (?:Young|Full).*?(\d+[,\.]\d+)ms',
    'serial':     r'Pause (?:Young|Full).*?(\d+[,\.]\d+)ms',
    'zgc':        r'Pause (?:Mark Start|Mark End|Relocate Start).*?(\d+[,\.]\d+)ms',
    'shenandoah': r'Pause (?:Init Mark|Final Mark|Init Update Refs|Final Update Refs).*?(\d+[,\.]\d+)ms',
    'zgcgen':     r'Pause (?:Mark Start|Mark End|Relocate Start).*?(\d+[,\.]\d+)ms',
}

def parse_ms(s):
    return float(s.replace(',', '.'))

def load_results(results_dir, logs_dir, duration=300):
    rows = {}
    for csv_file in sorted(Path(results_dir).glob("results_*.csv")):
        gc_name = csv_file.stem.replace("results_", "")
        try:
            df = pd.read_csv(csv_file)
            df = df[df['success'] == True]
            e = df['elapsed']
            rows[gc_name] = {
                'rps': len(df)/duration,
                'p99': e.quantile(0.99),
                'p999': e.quantile(0.999),
                'max': e.max(),
            }
        except: pass

    pauses = {}
    for log_file in sorted(Path(logs_dir).glob("gc_*.log")):
        gc_name = log_file.stem.replace("gc_", "")
        pattern = gc_pause_patterns.get(gc_name, r'Pause.*?(\d+[,\.]\d+)ms')
        vals = []
        try:
            with open(log_file) as f:
                for line in f:
                    m = re.search(pattern, line)
                    if m: vals.append(parse_ms(m.group(1)))
        except: pass
        pauses[gc_name] = np.array(vals) if vals else np.array([0.0])
    return rows, pauses

# Загружаем все сценарии
scenarios = {
    'Read-Heavy\n(20t, 80% GET)':   (HOME/"jmeter/results",       HOME/"gc_logs"),
    'Write-Heavy\n(20t, 80% POST)': (HOME/"jmeter/results_write",  HOME/"gc_logs_write"),
    'High Concurrency\n(50t)':      (HOME/"jmeter/results_hc",     HOME/"gc_logs_hc"),
    'Burst\n(20→60→20t)':           (HOME/"jmeter/results_burst",  HOME/"gc_logs_burst"),
}

all_results = {}
all_pauses = {}
for label, (rdir, ldir) in scenarios.items():
    r, p = load_results(rdir, ldir)
    all_results[label] = r
    all_pauses[label]  = p

fig, axes = plt.subplots(2, 2, figsize=(16, 11))
fig.suptitle('Java GC Performance Across Workload Scenarios\n'
             'JDK 21, 2 GB heap, Spring Boot REST application',
             fontsize=13, fontweight='bold')

scenario_labels = list(scenarios.keys())
x = np.arange(len(GCS))
w = 0.2
scenario_colors = ['#1565C0', '#2E7D32', '#E65100', '#6A1B9A']

# --- График 1: p99 latency по сценариям ---
ax = axes[0, 0]
for i, (label, color) in enumerate(zip(scenario_labels, scenario_colors)):
    vals = [all_results[label].get(gc, {}).get('p99', 0) for gc in GCS]
    offset = (i - 1.5) * w
    bars = ax.bar(x + offset, vals, w, label=label.replace('\n', ' '),
                  color=color, edgecolor='white', linewidth=0.5, alpha=0.9)
ax.set_title('p99 Latency by Scenario (ms)', fontweight='bold')
ax.set_ylabel('p99 latency (ms)')
ax.set_xticks(x)
ax.set_xticklabels(GC_LABELS)
ax.legend(fontsize=7, loc='upper left')
ax.grid(axis='y', alpha=0.3)
ax.axhline(y=10, color='red', linestyle='--', alpha=0.5, linewidth=1, label='10ms SLA')

# --- График 2: GC max pause по сценариям ---
ax = axes[0, 1]
for i, (label, color) in enumerate(zip(scenario_labels, scenario_colors)):
    vals = [all_pauses[label].get(gc, np.array([0])).max() for gc in GCS]
    offset = (i - 1.5) * w
    ax.bar(x + offset, vals, w, label=label.replace('\n', ' '),
           color=color, edgecolor='white', linewidth=0.5, alpha=0.9)
ax.set_title('Max GC Pause by Scenario (ms)', fontweight='bold')
ax.set_ylabel('Max GC pause (ms)')
ax.set_xticks(x)
ax.set_xticklabels(GC_LABELS)
ax.legend(fontsize=7, loc='upper left')
ax.grid(axis='y', alpha=0.3)
ax.axhline(y=10, color='red', linestyle='--', alpha=0.5, linewidth=1)

# --- График 3: Heatmap p99 по сценариям ---
ax = axes[1, 0]
matrix = []
short_labels = ['Read\nHeavy', 'Write\nHeavy', 'High\nConc.', 'Burst']
for gc in GCS:
    row = [all_results[s].get(gc, {}).get('p99', 0) for s in scenario_labels]
    matrix.append(row)
matrix = np.array(matrix, dtype=float)

im = ax.imshow(matrix, cmap='RdYlGn_r', aspect='auto', vmin=6, vmax=24)
ax.set_xticks(range(len(scenario_labels)))
ax.set_xticklabels(short_labels, fontsize=9)
ax.set_yticks(range(len(GCS)))
ax.set_yticklabels(GC_LABELS)
ax.set_title('p99 Latency Heatmap (ms)\nby GC × Scenario', fontweight='bold')
plt.colorbar(im, ax=ax, shrink=0.8, label='p99 (ms)')
for i in range(len(GCS)):
    for j in range(len(scenario_labels)):
        val = matrix[i, j]
        color = 'white' if val > 18 or val < 8 else 'black'
        ax.text(j, i, f'{val:.0f}ms', ha='center', va='center',
                fontsize=10, fontweight='bold', color=color)

# --- График 4: Burst фазы для каждого GC ---
ax = axes[1, 1]
burst_phase_data = {}
for gc_name in GCS:
    csv_file = HOME / f"jmeter/results_burst/results_{gc_name}.csv"
    if not csv_file.exists(): continue
    df = pd.read_csv(csv_file)
    df = df[df['success'] == True]
    df['timeStamp'] = pd.to_datetime(df['timeStamp'], unit='ms')
    start = df['timeStamp'].min()
    phases = []
    for w_start in range(0, 241, 30):
        mask = ((df['timeStamp'] >= start + pd.Timedelta(seconds=w_start)) &
                (df['timeStamp'] <  start + pd.Timedelta(seconds=w_start+30)))
        chunk = df[mask]['elapsed']
        if len(chunk) >= 10:
            phases.append((w_start + 15, chunk.quantile(0.99)))
    burst_phase_data[gc_name] = phases

for gc_name in GCS:
    if gc_name not in burst_phase_data: continue
    times = [p[0] for p in burst_phase_data[gc_name]]
    p99s  = [p[1] for p in burst_phase_data[gc_name]]
    ax.plot(times, p99s, marker='o', linewidth=2, markersize=5,
            color=COLORS[gc_name], label=gc_name.upper())

ax.axvspan(90, 150, alpha=0.1, color='red', label='Burst phase')
ax.axvline(x=90,  color='red', linestyle='--', alpha=0.4, linewidth=1)
ax.axvline(x=150, color='red', linestyle='--', alpha=0.4, linewidth=1)
ax.set_title('p99 Latency Over Time — Burst Test', fontweight='bold')
ax.set_xlabel('Time (seconds)')
ax.set_ylabel('p99 latency (ms)')
ax.legend(fontsize=8, loc='upper right')
ax.grid(alpha=0.3)
ax.text(120, ax.get_ylim()[1]*0.95 if ax.get_ylim()[1] > 0 else 30,
        'BURST\n(60t)', ha='center', va='top', fontsize=8,
        color='red', fontweight='bold')

plt.tight_layout()
out = OUTPUT / "gc_scenarios_comparison.png"
plt.savefig(out, dpi=150, bbox_inches='tight')
print(f"Saved: {out}")
plt.close()

# --- График 2: ZGC vs ZGC Generational ---
fig2, axes2 = plt.subplots(1, 3, figsize=(14, 5))
fig2.suptitle('ZGC vs Generational ZGC — JDK 21\n2 GB heap, Spring Boot REST',
              fontsize=12, fontweight='bold')

zgcgen_data = {
    'READ-HEAVY':  {'rps': 178.6, 'p99': 21, 'p999': 24, 'gc_max': 0.07, 'gc_p99': 0.04},
    'WRITE-HEAVY': {'rps': 178.9, 'p99': 6,  'p999': 9,  'gc_max': 0.07, 'gc_p99': 0.04},
    'BURST':       {'rps': 377.0, 'p99': 9,  'p999': 13, 'gc_max': 0.07, 'gc_p99': 0.04},
}

scenario_names = ['Read-Heavy', 'Write-Heavy', 'Burst']
zgc_p99    = [all_results[s].get('zgc', {}).get('p99', 0) for s in scenario_labels[:3]]
zgcgen_p99 = [zgcgen_data[k]['p99'] for k in ['READ-HEAVY', 'WRITE-HEAVY', 'BURST']]
zgc_rps    = [all_results[s].get('zgc', {}).get('rps', 0) for s in scenario_labels[:3]]
zgcgen_rps = [zgcgen_data[k]['rps'] for k in ['READ-HEAVY', 'WRITE-HEAVY', 'BURST']]

x3 = np.arange(3)
for ax2, (title, zgc_v, gen_v, ylabel) in zip(axes2, [
    ('p99 Latency (ms)', zgc_p99, zgcgen_p99, 'ms'),
    ('Throughput (req/s)', zgc_rps, zgcgen_rps, 'req/s'),
    ('Max GC Pause (ms)', [0.05, 0.03, 0.13], [0.07, 0.07, 0.07], 'ms'),
]):
    bars1 = ax2.bar(x3 - 0.2, zgc_v, 0.35, label='ZGC', color='#4CAF50', edgecolor='white')
    bars2 = ax2.bar(x3 + 0.2, gen_v, 0.35, label='ZGC Gen.', color='#8BC34A', edgecolor='white')
    ax2.set_title(title, fontweight='bold')
    ax2.set_ylabel(ylabel)
    ax2.set_xticks(x3)
    ax2.set_xticklabels(scenario_names)
    ax2.legend()
    ax2.grid(axis='y', alpha=0.3)
    for bar in list(bars1) + list(bars2):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.001,
                 f'{bar.get_height():.1f}', ha='center', va='bottom', fontsize=8)

plt.tight_layout()
out2 = OUTPUT / "zgc_vs_zgcgen.png"
plt.savefig(out2, dpi=150, bbox_inches='tight')
print(f"Saved: {out2}")
plt.close()
