import re
import matplotlib.pyplot as plt

def parse_vcd(filename):
    signals = {}
    id_to_name = {}
    times = []
    values = {}
    current_time = 0

    with open(filename, 'r') as f:
        in_defs = True
        for line in f:
            line = line.strip()
            if not line:
                continue
            if in_defs:
                if line.startswith('$var'):
                    parts = line.split()
                    sym = parts[3]
                    name = parts[4]
                    if name in ['clk', 'valid_in', 'valid_out', 'p4', 'dw_reg', 'out_data']:
                        id_to_name[sym] = name
                        values[name] = []
                elif line.startswith('$enddefinitions'):
                    in_defs = False
            else:
                if line.startswith('#'):
                    current_time = int(line[1:])
                    times.append(current_time)
                    for name in values:
                        last = values[name][-1] if values[name] else 0
                        values[name].append(last)
                elif line.startswith('b'):
                    val_bin, sym = line[1:].split()
                    if sym in id_to_name and values[id_to_name[sym]]:
                        values[id_to_name[sym]][-1] = int(val_bin, 2)
                else:
                    val, sym = line[0], line[1:]
                    if sym in id_to_name and values[id_to_name[sym]]:
                        values[id_to_name[sym]][-1] = int(val)
    return times, values

times, vals = parse_vcd('wafernet_trace.vcd')

fig, axes = plt.subplots(6, 1, figsize=(10, 7.5), sharex=True, dpi=150)
fig.suptitle('WaferNet-RTL Cycle-Accurate Verilator Timing Waveform (2-Stage Pipelined MAC)', fontsize=12, fontweight='bold')

plot_cfg = [
    ('clk',       'Clock (clk)',         '#2c3e50', True),
    ('valid_in',  'valid_in',            '#27ae60', True),
    ('p4',        'Input Pixel (p4)',    '#2980b9', False),
    ('dw_reg',    'Stage-1 DW ReLU',     '#8e44ad', False),
    ('valid_out', 'valid_out',           '#d35400', True),
    ('out_data',  'Stage-2 PW Output',   '#c0392b', False),
]

for ax, (key, label, color, is_bit) in zip(axes, plot_cfg):
    ax.step(times, vals[key], where='post', color=color, linewidth=2)
    ax.set_ylabel(label, fontsize=9, fontweight='bold', rotation=0, labelpad=65, va='center')
    ax.grid(True, linestyle=':', alpha=0.5)
    if is_bit:
        ax.set_ylim(-0.2, 1.3)
        ax.set_yticks([0, 1])
    else:
        for t, v in zip(times[::2], vals[key][::2]):
            if v > 0:
                ax.text(t + 0.3, v, str(v), fontsize=8, fontweight='bold', color=color)

axes[-1].set_xlabel('Simulation Time (Half-Clock Ticks @ 100 MHz = 5 ns/tick)', fontsize=10, fontweight='bold')
plt.tight_layout()
plt.savefig('wafernet_waveform.png')
plt.show()
