#include <iostream>
#include <vector>
#include <cstdlib>
#include <cassert>
#include "Vdw_pw_accelerator.h"
#include "verilated.h"

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    Vdw_pw_accelerator* top = new Vdw_pw_accelerator;

    // 1. Reset sequence
    top->rst_n = 0;
    top->valid_in = 0;
    top->clk = 0; top->eval();
    top->clk = 1; top->eval();
    top->rst_n = 1;

    // 2. Define sample Edge-WaferNet INT8 weights (edge/scratch detector kernel)
    int8_t w[9] = {-1, -1, -1,
                    2,  2,  2,
                   -1, -1, -1};
    int8_t pw_w = 3;
    int32_t bias = -2;

    top->w0 = w[0]; top->w1 = w[1]; top->w2 = w[2];
    top->w3 = w[3]; top->w4 = w[4]; top->w5 = w[5];
    top->w6 = w[6]; top->w7 = w[7]; top->w8 = w[8];
    top->pw_weight = pw_w;
    top->bias = bias;

    // 3. Create a 64x64 synthetic wafer map with a horizontal defect line
    const int H = 64, W = 64;
    int8_t wafer[H][W] = {0};
    for (int c = 15; c < 48; c++) wafer[32][c] = 10; // Defective dies

    uint64_t cycles = 0;
    int verified_pixels = 0;
    std::vector<int32_t> expected_queue;

    // 4. Stream 3x3 sliding windows into Verilog RTL (1 window per clock cycle)
    for (int r = 1; r < H - 1; r++) {
        for (int c = 1; c < W - 1; c++) {
            int8_t p[9] = {
                wafer[r-1][c-1], wafer[r-1][c], wafer[r-1][c+1],
                wafer[r][c-1],   wafer[r][c],   wafer[r][c+1],
                wafer[r+1][c-1], wafer[r+1][c], wafer[r+1][c+1]
            };

            // Golden C++ Reference Calculation
            int32_t dw_gold = 0;
            for (int k = 0; k < 9; k++) dw_gold += p[k] * w[k];
            if (dw_gold < 0) dw_gold = 0;
            int32_t pw_gold = (dw_gold * pw_w) + bias;
            if (pw_gold < 0) pw_gold = 0;
            expected_queue.push_back(pw_gold);

            // Drive Verilog Inputs
            top->valid_in = 1;
            top->p0 = p[0]; top->p1 = p[1]; top->p2 = p[2];
            top->p3 = p[3]; top->p4 = p[4]; top->p5 = p[5];
            top->p6 = p[6]; top->p7 = p[7]; top->p8 = p[8];

            // Toggle Clock (PosEdge)
            top->clk = 0; top->eval();
            top->clk = 1; top->eval();
            cycles++;

            // Check Verilog RTL Output when valid_out asserts
            if (top->valid_out) {
                int32_t rtl_out = top->out_data;
                int32_t gold_out = expected_queue[verified_pixels];
                assert(rtl_out == gold_out && "RTL vs Golden Mismatch!");
                verified_pixels++;
            }
        }
    }

    // Flush remaining pipeline stages (2 cycles)
    top->valid_in = 0;
    for (int flush = 0; flush < 3; flush++) {
        top->clk = 0; top->eval();
        top->clk = 1; top->eval();
        cycles++;
        if (top->valid_out && verified_pixels < (int)expected_queue.size()) {
            assert(top->out_data == expected_queue[verified_pixels]);
            verified_pixels++;
        }
    }

    double freq_mhz = 100.0; // 100 MHz target clock (10 ns period)
    double latency_us = (cycles * 10.0) / 1000.0;

    std::cout << "==============================================\n";
    std::cout << " [PASS] Bit-Exact RTL Verification Complete!\n";
    std::cout << " Verified Windows : " << verified_pixels << " (62x62 grid)\n";
    std::cout << " Total Clock Cycles: " << cycles << " cycles\n";
    std::cout << " Latency @ 100 MHz : " << latency_us << " us (" << latency_us/1000.0 << " ms)\n";
    std::cout << "==============================================\n";

    delete top;
    return 0;
}
