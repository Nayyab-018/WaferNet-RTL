import subprocess, re
import matplotlib.pyplot as plt

lanes_list = [1, 4, 8, 16]
cell_counts = []
dff_counts = []
latencies_us = []

TOTAL_NETWORK_MACS = 305000  # ~0.61 MFLOPs for full 8-layer Edge-WaferNet
CLOCK_MHZ = 100.0            # 100 MHz clock (10 ns period)

for lanes in lanes_list:
    # Override LANES parameter in Yosys and synthesize
    cmd = f'yosys -p "read_verilog wafernet_systolic.v; chparam -set LANES {lanes} wafernet_systolic; synth -top wafernet_systolic; stat"'
    res = subprocess.check_output(cmd, shell=True, text=True)
    
    cells = int(re.search(r"Number of cells:\s+(\d+)", res).group(1))
    dffs = int(re.search(r"\$_DFF_PN0_\s+(\d+)", res).group(1))
    
    # Effective throughput: 9 DW MACs + `lanes` PW MACs per cycle
    macs_per_cycle = 9 + lanes
    total_cycles = TOTAL_NETWORK_MACS / macs_per_cycle
    latency_us = (total_cycles * (1000.0 / CLOCK_MHZ)) / 1000.0
    
    cell_counts.append(cells)
    dff_counts.append(dffs)
    latencies_us.append(latency_us)
    print(f"LANES={lanes:2d} | Logic Cells={cells:6d} | Flip-Flops={dffs:4d} | Full-Net Latency @ 100MHz = {latency_us:6.2f} us ({latency_us/1000:.4f} ms)")

# Plot Publication-Ready Pareto Curve
fig, ax1 = plt.subplots(figsize=(8, 4.8), dpi=150)

color1 = '#1f77b4'
ax1.set_xlabel('Parallel Pointwise Hardware Lanes (LANES)', fontsize=11, fontweight='bold')
ax1.set_ylabel('Total Synthesized Logic Cells (Yosys)', color=color1, fontsize=11, fontweight='bold')
l1 = ax1.plot(lanes_list, cell_counts, marker='o', linewidth=2.5, color=color1, label='Silicon Area (Logic Cells)')
ax1.tick_params(axis='y', labelcolor=color1)
ax1.set_xticks(lanes_list)
ax1.grid(True, linestyle='--', alpha=0.4)

ax2 = ax1.twinx()
color2 = '#d62728'
ax2.set_ylabel('Full Edge-WaferNet Latency @ 100 MHz (µs)', color=color2, fontsize=11, fontweight='bold')
l2 = ax2.plot(lanes_list, latencies_us, marker='s', linewidth=2.5, linestyle='--', color=color2, label='Inference Latency (µs)')
ax2.tick_params(axis='y', labelcolor=color2)

plt.title('WaferNet-RTL Design-Space Exploration: Area vs. Latency @ 100 MHz', fontsize=12, fontweight='bold')
lines = l1 + l2
labels = [l.get_label() for l in lines]
ax1.legend(lines, labels, loc='center right')
plt.tight_layout()
plt.savefig('wafernet_rtl_pareto.png')
plt.show()
