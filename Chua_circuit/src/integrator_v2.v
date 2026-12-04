`include "chua_defs.vh"

module integrator_v2 (
  input  wire                        clk,
  input  wire                        rst_n,
  input  wire                        en,
  input  wire signed [`FP_WIDTH-1:0] v1_in,
  input  wire signed [`FP_WIDTH-1:0] i_nr_in,
  output reg  signed [`FP_WIDTH-1:0] v2_out
);
  `CHUA_PKG_ITEMS

  reg signed [`FP_WIDTH-1:0] i_r6;
  reg signed [`FP_WIDTH-1:0] i_c1;
  reg signed [`FP_WIDTH-1:0] dv2;

  always @(*) begin
    // Current flowing from V1 into V2 through R6
    i_r6 = fp_mul((v1_in - v2_out), G_R6);

    // Net current charging capacitor C1
    i_c1 = i_r6 - i_nr_in;

    // Forward Euler delta
    dv2  = fp_mul(DT_OVER_C1, i_c1);
  end

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      v2_out <= {`FP_WIDTH{1'b0}};
    end else if (en) begin
      v2_out <= v2_out + dv2;
    end
  end

endmodule