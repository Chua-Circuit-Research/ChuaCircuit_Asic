module chua_top
  import chua_pkg::*;
(
  input  logic clk,
  input  logic rst_n,
  input  logic en,
  output fp_t  v1_out,
  output fp_t  v2_out,
  output fp_t  il_out
);

  fp_t i_nr;

  // Nonlinear Chua diode (D1, D2, U1, R1-R8)
  chua_diode u_diode (
    .v2_in    (v2_out),
    .i_nr_out (i_nr)
  );

  // Node V1 and Inductor L1 state tank
  integrator_v1 u_int_v1 (
    .clk    (clk),
    .rst_n  (rst_n),
    .en     (en),
    .v2_in  (v2_out),
    .v1_out (v1_out),
    .il_out (il_out)
  );

  // Node V2 state capacitor
  integrator_v2 u_int_v2 (
    .clk    (clk),
    .rst_n  (rst_n),
    .en     (en),
    .v1_in  (v1_out),
    .i_nr_in(i_nr),
    .v2_out (v2_out)
  );

endmodule : chua_top