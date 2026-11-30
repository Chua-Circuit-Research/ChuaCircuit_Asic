module integrator_v2
  import chua_pkg::*;
(
  input  logic clk,
  input  logic rst_n,
  input  logic en,
  input  fp_t  v1_in,
  input  fp_t  i_nr_in,
  output fp_t  v2_out
);

  fp_t i_r6;
  fp_t i_c1;
  fp_t dv2;

  always_comb begin
    // Current flowing from V1 into V2 through R6
    i_r6 = fp_mul((v1_in - v2_out), G_R6);

    // Net current charging capacitor C1
    i_c1 = i_r6 - i_nr_in;

    // Forward Euler delta
    dv2  = fp_mul(DT_OVER_C1, i_c1);
  end

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      v2_out <= '0;
    end else if (en) begin
      v2_out <= v2_out + dv2;
    end
  end

endmodule : integrator_v2