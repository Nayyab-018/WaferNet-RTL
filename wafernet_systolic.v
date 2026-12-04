// Parameterized Multi-Lane Systolic Accelerator for Edge-WaferNet
module wafernet_systolic #(
    parameter DATA_W = 8,
    parameter ACC_W  = 24,
    parameter LANES  = 4   // Number of parallel Pointwise output channels
)(
    input  wire                                clk,
    input  wire                                rst_n,
    input  wire                                valid_in,
    // Shared 3x3 input wafer window
    input  wire signed [DATA_W-1:0]            p0, p1, p2, p3, p4, p5, p6, p7, p8,
    // Shared 3x3 Depthwise kernel weights
    input  wire signed [DATA_W-1:0]            w0, w1, w2, w3, w4, w5, w6, w7, w8,
    // Packed Pointwise weights & biases for all parallel LANES
    input  wire signed [LANES*DATA_W-1:0]      pw_weights_flat,
    input  wire signed [LANES*ACC_W-1:0]       biases_flat,
    // Packed multi-channel outputs
    output reg  signed [LANES*ACC_W-1:0]       out_data_flat,
    output reg                                 valid_out
);

    // Stage 1: Shared 3x3 Depthwise Convolution
    wire signed [ACC_W-1:0] dw_sum;
    assign dw_sum = (p0 * w0) + (p1 * w1) + (p2 * w2) +
                    (p3 * w3) + (p4 * w4) + (p5 * w5) +
                    (p6 * w6) + (p7 * w7) + (p8 * w8);

    reg signed [ACC_W-1:0] dw_reg;
    reg                    valid_s1;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            dw_reg   <= 0;
            valid_s1 <= 1'b0;
        end else begin
            dw_reg   <= (dw_sum > 0) ? dw_sum : {ACC_W{1'b0}};
            valid_s1 <= valid_in;
        end
    end

    // Stage 2: Parallel Pointwise Lanes (Generated Hardware MAC Array)
    genvar i;
    generate
        for (i = 0; i < LANES; i = i + 1) begin : lane_gen
            wire signed [DATA_W-1:0] w_lane = pw_weights_flat[i*DATA_W +: DATA_W];
            wire signed [ACC_W-1:0]  b_lane = biases_flat[i*ACC_W +: ACC_W];
            wire signed [ACC_W-1:0]  prod   = (dw_reg * w_lane) + b_lane;

            always @(posedge clk or negedge rst_n) begin
                if (!rst_n) begin
                    out_data_flat[i*ACC_W +: ACC_W] <= 0;
                end else begin
                    out_data_flat[i*ACC_W +: ACC_W] <= (prod > 0) ? prod : {ACC_W{1'b0}};
                end
            end
        end
    endgenerate

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) valid_out <= 1'b0;
        else        valid_out <= valid_s1;
    end

endmodule
