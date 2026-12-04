`ifndef CHUA_DEFS_VH
`define CHUA_DEFS_VH

`timescale 1ns/1ps

// Adjust bit widths to match your original chua_pkg.sv
`define FP_WIDTH 16
`define FP_FRAC  12

// Example fixed-point parameters (update with your exact values)
localparam signed [`FP_WIDTH-1:0] BP         = 16'sh1000; //  1.0
localparam signed [`FP_WIDTH-1:0] GB         = -16'sh0B6D; // -5/7
localparam signed [`FP_WIDTH-1:0] HALF_GA_GB = -16'sh036E; //  0.5 * (Ga - Gb)
localparam signed [`FP_WIDTH-1:0] G_R6       = 16'sh0800; //  0.5
localparam signed [`FP_WIDTH-1:0] DT_OVER_C1 = 16'sh019A; //  0.1
localparam signed [`FP_WIDTH-1:0] DT_OVER_C2 = 16'sh0029; //  0.01
localparam signed [`FP_WIDTH-1:0] DT_OVER_L1 = 16'sh003D; //  0.015
localparam signed [`FP_WIDTH-1:0] V1_SEED    = 16'sh019A; //  0.1

// Signed fixed-point multiplication function
function signed [`FP_WIDTH-1:0] fp_mul;
  input signed [`FP_WIDTH-1:0] a;
  input signed [`FP_WIDTH-1:0] b;
  reg signed [(2*`FP_WIDTH)-1:0] prod;
  begin
    prod   = a * b;
    fp_mul = prod[`FP_FRAC + `FP_WIDTH - 1 : `FP_FRAC];
  end
endfunction

`endif