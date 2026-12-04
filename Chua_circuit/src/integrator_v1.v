`include "chua_defs.vh"

module integrator_v1 (
  input  wire                        clk,
  input  wire                        rst_n,
  input  wire                        en,
  input  wire signed [`FP_WIDTH-1:0] v2_in,
  output reg  signed [`FP_WIDTH-1:0] v1_out,
  output reg  signed [`FP_WIDTH-1:0] il_out
);
  `CHUA_PKG_ITEMS

  reg signed [`FP_WIDTH-1:0] i_r6;
  reg signed [`FP_WIDTH-1:0] i_c2;
  reg signed [`FP_WIDTH-1:0] dv1;
  reg signed [`FP_WIDTH-1:0] dil;

  always @(*) begin
    // Current flowing from V2 into V1 through R6
    i_r6 = fp_mul((v2_in - v1_out), G_R6);

    // Net current charging capacitor C2
    i_c2 = i_r6 - il_out;

    // Forward Euler deltas
    dv1  = fp_mul(DT_OVER_C2, i_c2);
    dil  = fp_mul(DT_OVER_L1, v1_out);
  end

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      v1_out <= V1_SEED; // Kick-start oscillation
      il_out <= {`FP_WIDTH{1'b0}};
    end else if (en) begin
      v1_out <= v1_out + dv1;
      il_out <= il_out + dil;
    end
  end

endmodule