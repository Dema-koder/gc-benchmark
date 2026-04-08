import pandas as pd
import numpy as np
import re
from pathlib import Path

HOME = Path.home() / "gc-benchmark"

configs = {
    "512MB": (HOME / "jmeter/results_512m", HOME / "gc_logs_512m"),
    "2GB":   (HOME / "jmeter/results",      HOME / "gc_logs"),
}

def parse_ms(s):
    return float(s.replace(',', '.'))

gc_pause_patterns = {
    'g1':         r'Pause (?:Young|Mixed|Full).*?(\d+[,\.]\d+)ms',
    'parallel':   r'Pause (?:Young|Full).*?(\d+[,\.]\d+)ms',
    'serial':     r'Pause (?:Young|Full).*?(\d+[,\.]\d+)ms',
    'zgc':        r'Pause (?:Mark Start|Mark End|Relocate Start).*?(\d+[,\.]\d+)ms',
    'shenandoah': r'Pause (?:Init Mark|Final Mark|Init Update Refs|Final Update Refs).*?(\d+[,\.]\d+)ms',
}

for heap_label, (results_dir, logs_dir) in configs.items():
    print(f"\n{'='*60}")
    print(f"HEAP: {heap_label}")
    print(f"{'='*60}")
    print(f"{'GC':<12} {'RPS':>7} {'p99':>7} {'p999':>7} {'Max':>7} {'GC_max':>9} {'GC_p99':>9}")
    print("-" * 60)

    rows = {}
    for csv_file in sorted(results_dir.glob("results_*.csv")):
        gc_name = csv_file.stem.replace("results_", "")
        try:
            df = pd.read_csv(csv_file)
            df = df[df['success'] == True]
            e = df['elapsed']
            rows[gc_name] = {
                'rps': len(df)/300,
                'p99': e.quantile(0.99),
                'p999': e.quantile(0.999),
                'max': e.max(),
            }
        except Exception as ex:
            print(f"  Error {csv_file}: {ex}")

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
        pauses[gc_name] = np.array(vals) if vals else np.array([])

    for gc_name, r in sorted(rows.items(), key=lambda x: x[1]['p99']):
        p = pauses.get(gc_name, np.array([]))
        gc_max = f"{p.max():.2f}ms" if len(p) > 0 else "N/A"
        gc_p99 = f"{np.percentile(p,99):.2f}ms" if len(p) > 0 else "N/A"
        print(f"{gc_name:<12} {r['rps']:>7.1f} {r['p99']:>7.1f} {r['p999']:>7.1f} {r['max']:>7.1f} {gc_max:>9} {gc_p99:>9}")

# Добавляем 4GB
configs["4GB"] = (HOME / "jmeter/results_4g", HOME / "gc_logs_4g")

for heap_label, (results_dir, logs_dir) in {"4GB": (HOME / "jmeter/results_4g", HOME / "gc_logs_4g")}.items():
    print(f"\n{'='*60}")
    print(f"HEAP: {heap_label}")
    print(f"{'='*60}")
    print(f"{'GC':<12} {'RPS':>7} {'p99':>7} {'p999':>7} {'Max':>7} {'GC_max':>9} {'GC_p99':>9}")
    print("-" * 60)

    rows = {}
    for csv_file in sorted(results_dir.glob("results_*.csv")):
        gc_name = csv_file.stem.replace("results_", "")
        try:
            df = pd.read_csv(csv_file)
            df = df[df['success'] == True]
            e = df['elapsed']
            rows[gc_name] = {
                'rps': len(df)/300,
                'p99': e.quantile(0.99),
                'p999': e.quantile(0.999),
                'max': e.max(),
            }
        except Exception as ex:
            print(f"  Error {csv_file}: {ex}")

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
        pauses[gc_name] = np.array(vals) if vals else np.array([])

    for gc_name, r in sorted(rows.items(), key=lambda x: x[1]['p99']):
        p = pauses.get(gc_name, np.array([]))
        gc_max = f"{p.max():.2f}ms" if len(p) > 0 else "N/A"
        gc_p99 = f"{np.percentile(p,99):.2f}ms" if len(p) > 0 else "N/A"
        print(f"{gc_name:<12} {r['rps']:>7.1f} {r['p99']:>7.1f} {r['p999']:>7.1f} {r['max']:>7.1f} {gc_max:>9} {gc_p99:>9}")
