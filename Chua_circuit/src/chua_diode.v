`include "chua_defs.vh"

module chua_diode (
  input  wire signed [`FP_WIDTH-1:0] v2_in,
  output reg  signed [`FP_WIDTH-1:0] i_nr_out
);
  `CHUA_PKG_ITEMS
  
  reg signed [`FP_WIDTH-1:0] v2_plus_bp;
  reg signed [`FP_WIDTH-1:0] v2_minus_bp;
  reg signed [`FP_WIDTH-1:0] abs_plus;
  reg signed [`FP_WIDTH-1:0] abs_minus;
  reg signed [`FP_WIDTH-1:0] abs_diff;
  reg signed [`FP_WIDTH-1:0] term_linear;
  reg signed [`FP_WIDTH-1:0] term_nonlin;

  always @(*) begin
    // Compute |V2 + Bp| - |V2 - Bp|
    v2_plus_bp  = v2_in + BP;
    v2_minus_bp = v2_in - BP;

    abs_plus    = (v2_plus_bp < 0)  ? -v2_plus_bp  : v2_plus_bp;
    abs_minus   = (v2_minus_bp < 0) ? -v2_minus_bp : v2_minus_bp;
    abs_diff    = abs_plus - abs_minus;

    // g(V2) = Gb * V2 + 0.5 * (Ga - Gb) * (|V2 + Bp| - |V2 - Bp|)
    term_linear = fp_mul(GB, v2_in);
    term_nonlin = fp_mul(HALF_GA_GB, abs_diff);

    i_nr_out    = term_linear + term_nonlin;
  end

endmodule