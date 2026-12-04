`include "chua_defs.vh"

module chua_top (
  input  wire                        clk,
  input  wire                        rst_n,
  input  wire                        en,
  output wire signed [`FP_WIDTH-1:0] v1_out,
  output wire signed [`FP_WIDTH-1:0] v2_out,
  output wire signed [`FP_WIDTH-1:0] il_out
);
  //`CHUA_PKG_ITEMS

  wire signed [`FP_WIDTH-1:0] i_nr;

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
    .clk     (clk),
    .rst_n   (rst_n),
    .en      (en),
    .v1_in   (v1_out),
    .i_nr_in (i_nr),
    .v2_out  (v2_out)
  );

endmodule