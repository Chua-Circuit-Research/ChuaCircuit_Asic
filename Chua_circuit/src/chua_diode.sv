module chua_diode
  import chua_pkg::*;
(
  input  fp_t v2_in,
  output fp_t i_nr_out
);

  fp_t v2_plus_bp;
  fp_t v2_minus_bp;
  fp_t abs_plus;
  fp_t abs_minus;
  fp_t abs_diff;
  fp_t term_linear;
  fp_t term_nonlin;

  always_comb begin
    // Compute |V2 + Bp| - |V2 - Bp|
    v2_plus_bp  = v2_in + BP;
    v2_minus_bp = v2_in - BP;

    // ? --> if else 
    // if less than 0 than first option 
    //doing it for the absolute value stuff
    abs_plus    = (v2_plus_bp < 0)  ? -v2_plus_bp  : v2_plus_bp;
    abs_minus   = (v2_minus_bp < 0) ? -v2_minus_bp : v2_minus_bp;
    abs_diff    = abs_plus - abs_minus;

    // g(V2) = Gb * V2 + 0.5 * (Ga - Gb) * (|V2 + Bp| - |V2 - Bp|)
    term_linear = fp_mul(GB, v2_in);
    term_nonlin = fp_mul(HALF_GA_GB, abs_diff);

    i_nr_out    = term_linear + term_nonlin;
  end

endmodule : chua_diode