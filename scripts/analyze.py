import pandas as pd
import numpy as np
import os
import re
from pathlib import Path

RESULTS_DIR = Path.home() / "gc-benchmark/jmeter/results"
GC_LOGS_DIR = Path.home() / "gc-benchmark/gc_logs"

# ============ Анализ JMeter результатов ============
print("=" * 60)
print("JMETER RESULTS SUMMARY")
print("=" * 60)

results = {}
for csv_file in sorted(RESULTS_DIR.glob("results_*.csv")):
    gc_name = csv_file.stem.replace("results_", "")
    try:
        df = pd.read_csv(csv_file)
        df = df[df['success'] == True]
        elapsed = df['elapsed']
        results[gc_name] = {
            'count': len(df),
            'throughput': len(df) / 300,
            'avg': elapsed.mean(),
            'median': elapsed.median(),
            'p95': elapsed.quantile(0.95),
            'p99': elapsed.quantile(0.99),
            'p999': elapsed.quantile(0.999),
            'max': elapsed.max(),
        }
        r = results[gc_name]
        print(f"\n{'='*40}")
        print(f"GC: {gc_name.upper()}")
        print(f"  Requests:    {r['count']:,}")
        print(f"  Throughput:  {r['throughput']:.1f} req/s")
        print(f"  Avg:         {r['avg']:.1f} ms")
        print(f"  Median:      {r['median']:.1f} ms")
        print(f"  p95:         {r['p95']:.1f} ms")
        print(f"  p99:         {r['p99']:.1f} ms")
        print(f"  p999:        {r['p999']:.1f} ms")
        print(f"  Max:         {r['max']:.1f} ms")
    except Exception as e:
        print(f"Error reading {csv_file}: {e}")

# ============ Анализ GC логов ============
print("\n" + "=" * 60)
print("GC PAUSE ANALYSIS")
print("=" * 60)

def parse_ms(s):
    # Заменяем запятую на точку (русская локаль)
    return float(s.replace(',', '.'))

gc_pause_patterns = {
    'g1':         r'Pause (?:Young|Mixed|Full).*?(\d+[,\.]\d+)ms',
    'parallel':   r'Pause (?:Young|Full).*?(\d+[,\.]\d+)ms',
    'serial':     r'Pause (?:Young|Full).*?(\d+[,\.]\d+)ms',
    'zgc':        r'Pause (?:Mark Start|Mark End|Relocate Start).*?(\d+[,\.]\d+)ms',
    'shenandoah': r'Pause (?:Init Mark|Final Mark|Init Update Refs|Final Update Refs).*?(\d+[,\.]\d+)ms',
}

gc_pause_data = {}
for log_file in sorted(GC_LOGS_DIR.glob("gc_*.log")):
    gc_name = log_file.stem.replace("gc_", "")
    pauses = []
    pattern = gc_pause_patterns.get(gc_name, r'Pause.*?(\d+[,\.]\d+)ms')
    try:
        with open(log_file, 'r') as f:
            for line in f:
                match = re.search(pattern, line)
                if match:
                    pauses.append(parse_ms(match.group(1)))

        gc_pause_data[gc_name] = pauses
        if pauses:
            arr = np.array(pauses)
            print(f"\nGC: {gc_name.upper()}")
            print(f"  Total pauses:  {len(arr)}")
            print(f"  Avg pause:     {arr.mean():.3f} ms")
            print(f"  p99 pause:     {np.percentile(arr, 99):.3f} ms")
            print(f"  Max pause:     {arr.max():.3f} ms")
            print(f"  Total GC time: {arr.sum():.1f} ms")
        else:
            print(f"\nGC: {gc_name.upper()} — no pause data found")
    except Exception as e:
        print(f"Error reading {log_file}: {e}")

# ============ Сравнительная таблица ============
print("\n" + "=" * 60)
print("COMPARISON TABLE (sorted by p99 latency)")
print("=" * 60)
print(f"{'GC':<12} {'RPS':>7} {'Avg':>7} {'p95':>7} {'p99':>7} {'p999':>7} {'Max':>7} {'GC p99pause':>12}")
print("-" * 70)

for gc_name, r in sorted(results.items(), key=lambda x: x[1]['p99']):
    pauses = gc_pause_data.get(gc_name, [])
    gc_p99 = f"{np.percentile(pauses, 99):.2f}ms" if pauses else "N/A"
    print(f"{gc_name:<12} {r['throughput']:>7.1f} {r['avg']:>7.1f} "
          f"{r['p95']:>7.1f} {r['p99']:>7.1f} {r['p999']:>7.1f} {r['max']:>7.1f} {gc_p99:>12}")

print("\n* Serial и Shenandoah: тест завершился досрочно из-за thread starvation")
