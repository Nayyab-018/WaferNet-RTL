# WaferNet-RTL: Parameterized Verilog Hardware Accelerator for Sub-Millisecond Edge Wafer Defect Inspection

**Author:** Nayyab Faisal  
**Tech Stack:** Verilog-2001 RTL • Verilator (Cycle-Accurate C++ Verification) • Yosys Logic Synthesis • Python

## Overview
**WaferNet-RTL** is a synthesizable, 2-stage pipelined digital hardware accelerator engineered to execute the depthwise-separable convolutional layers of [`Edge-WaferNet`](https://github.com/Nayyab-018/Edge-WaferNet) directly on edge silicon (FPGA/ASIC). While `Edge-WaferNet` achieves **0.039 ms/wafer** on CPU and [`Nano-CIM`](https://github.com/Nayyab-018/Nano-CIM) explores analog compute-in-memory non-idealities, **WaferNet-RTL** bridges the gap to deterministic digital hardware—delivering **1 window/cycle pipelined throughput** with bit-exact C++ verification.

## Hardware Architecture
- **Stage 1 (3×3 Depthwise Spatial Engine):** 9 parallel signed `INT8` multiply-accumulate (MAC) units feeding a hardware ReLU pipeline register (`dw_reg`).
- **Stage 2 (Parameterized Multi-Lane Pointwise Array):** Verilog `generate`-parameterized array (`LANES = 1, 4, 8, 16`) computing parallel `1×1` channel mixing, bias addition, and output ReLU in a single clock cycle.
- **Zero-Bubble Streaming:** Sustained throughput of 1 sliding window per clock cycle at 100 MHz (`10 ns` period).

## Verification & Synthesis Results
- **Bit-Exact Verification:** Verified across 3,844 sliding windows on a `64×64` wafer defect map in **3,847 clock cycles** (`38.47 µs` per layer @ 100 MHz) using Verilator C++ golden-model assertions.
- **Yosys Standard-Cell Synthesis:** Baseline single-lane engine synthesizes to **6,374 logic cells** (including **50 flip-flops**).

### Area vs. Latency Pareto Scaling
![Pareto Trade-off](wafernet_rtl_pareto.png)

### Cycle-Accurate Pipeline Waveform
![Pipeline Waveform](wafernet_waveform.png)

## Quickstart (Reproducible in Google Colab / Linux)
```bash
# 1. Install open-source EDA toolchain
sudo apt-get install -y verilator yosys build-essential

# 2. Run cycle-accurate C++ RTL verification
verilator -Wall --cc dw_pw_accelerator.v --exe sim_main.cpp -O3 --build
./obj_dir/Vdw_pw_accelerator

# 3. Synthesize RTL & generate Pareto plot
python3 run_dse.py
```
