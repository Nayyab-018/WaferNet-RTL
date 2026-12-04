#include "Vdw_pw_accelerator.h"
#include "verilated.h"
#include "verilated_vcd_c.h"

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    Verilated::traceEverOn(true);
    Vdw_pw_accelerator* top = new Vdw_pw_accelerator;
    VerilatedVcdC* tfp = new VerilatedVcdC;
    top->trace(tfp, 99);
    tfp->open("wafernet_trace.vcd");

    vluint64_t main_time = 0;
    auto tick = [&]() {
        top->clk = 0; top->eval(); tfp->dump(main_time++);
        top->clk = 1; top->eval(); tfp->dump(main_time++);
    };

    top->rst_n = 0; top->valid_in = 0;
    tick(); tick();
    top->rst_n = 1;

    // Set weights
    top->w0=1; top->w1=2; top->w2=1;
    top->w3=2; top->w4=4; top->w5=2;
    top->w6=1; top->w7=2; top->w8=1;
    top->pw_weight = 2; top->bias = 0;

    // Stream 6 consecutive wafer defect windows
    int vals[6] = {0, 5, 12, 8, 2, 0};
    for (int i = 0; i < 6; i++) {
        top->valid_in = 1;
        top->p4 = vals[i]; // Center pixel spike
        tick();
    }
    top->valid_in = 0;
    tick(); tick(); tick();

    tfp->close();
    delete top;
    return 0;
}
