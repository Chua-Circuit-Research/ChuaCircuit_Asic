module integrator_v1
  import chua_pkg::*;
(
  input  logic clk,
  input  logic rst_n,
  input  logic en,
  input  fp_t  v2_in,
  output fp_t  v1_out,
  output fp_t  il_out
);

  fp_t i_r6;
  fp_t i_c2;
  fp_t dv1;
  fp_t dil;

  always_comb begin
    // Current flowing from V2 into V1 through R6
    i_r6 = fp_mul((v2_in - v1_out), G_R6);

    // Net current charging capacitor C2
    i_c2 = i_r6 - il_out;

    // Forward Euler deltas
    dv1  = fp_mul(DT_OVER_C2, i_c2);
    dil  = fp_mul(DT_OVER_L1, v1_out);
  end

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      v1_out <= V1_SEED; // Kick-start oscillation
      il_out <= '0;
    end else if (en) begin
      v1_out <= v1_out + dv1;
      il_out <= il_out + dil;
    end
  end

endmodule : integrator_v1