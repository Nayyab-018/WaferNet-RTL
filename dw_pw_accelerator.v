// Edge-WaferNet Hardware Accelerator: 3x3 Depthwise + 1x1 Pointwise + ReLU RTL
module dw_pw_accelerator #(
    parameter DATA_W = 8,
    parameter ACC_W  = 24
)(
    input  wire                     clk,
    input  wire                     rst_n,
    input  wire                     valid_in,
    // 3x3 flattened wafer window (9 pixels, signed 8-bit)
    input  wire signed [DATA_W-1:0] p0, p1, p2, p3, p4, p5, p6, p7, p8,
    // 3x3 Depthwise kernel weights
    input  wire signed [DATA_W-1:0] w0, w1, w2, w3, w4, w5, w6, w7, w8,
    // 1x1 Pointwise channel mixing weight & bias
    input  wire signed [DATA_W-1:0] pw_weight,
    input  wire signed [ACC_W-1:0]  bias,
    // Outputs
    output reg  signed [ACC_W-1:0]  out_data,
    output reg                      valid_out
);

    // Stage 1: Parallel 3x3 Depthwise Multiply-Accumulate (Combinational Tree)
    wire signed [ACC_W-1:0] dw_sum;
    assign dw_sum = (p0 * w0) + (p1 * w1) + (p2 * w2) +
                    (p3 * w3) + (p4 * w4) + (p5 * w5) +
                    (p6 * w6) + (p7 * w7) + (p8 * w8);

    // Stage 2: Pipeline Register for Depthwise Output + Hardware ReLU
    reg signed [ACC_W-1:0] dw_reg;
    reg                    valid_s1;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            dw_reg   <= 0;
            valid_s1 <= 1'b0;
        end else begin
            // Hardware ReLU after Depthwise Conv
            dw_reg   <= (dw_sum > 0) ? dw_sum : {ACC_W{1'b0}};
            valid_s1 <= valid_in;
        end
    end

    // Stage 3: 1x1 Pointwise Multiply + Bias + ReLU Output Register
    wire signed [ACC_W-1:0] pw_res;
    assign pw_res = (dw_reg * pw_weight) + bias;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            out_data  <= 0;
            valid_out <= 1'b0;
        end else begin
            out_data  <= (pw_res > 0) ? pw_res : {ACC_W{1'b0}};
            valid_out <= valid_s1;
        end
    end

endmodule
