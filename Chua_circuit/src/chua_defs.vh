`timescale 1ns/1ps

// Port-width macros (can be used in module port lists)
`define FP_WIDTH 16
`define FP_FRAC  12

// Macro containing localparams & fp_mul to expand INSIDE each module
`define CHUA_PKG_ITEMS \
  localparam signed [`FP_WIDTH-1:0] BP         = 16'sh1000; \
  localparam signed [`FP_WIDTH-1:0] GB         = -16'sh0B6D; \
  localparam signed [`FP_WIDTH-1:0] HALF_GA_GB = -16'sh036E; \
  localparam signed [`FP_WIDTH-1:0] G_R6       = 16'sh0800; \
  localparam signed [`FP_WIDTH-1:0] DT_OVER_C1 = 16'sh019A; \
  localparam signed [`FP_WIDTH-1:0] DT_OVER_C2 = 16'sh0029; \
  localparam signed [`FP_WIDTH-1:0] DT_OVER_L1 = 16'sh003D; \
  localparam signed [`FP_WIDTH-1:0] V1_SEED    = 16'sh019A; \
  function signed [`FP_WIDTH-1:0] fp_mul; \
    input signed [`FP_WIDTH-1:0] a; \
    input signed [`FP_WIDTH-1:0] b; \
    reg signed [(2*`FP_WIDTH)-1:0] prod; \
    begin \
      prod   = a * b; \
      fp_mul = prod[`FP_FRAC + `FP_WIDTH - 1 : `FP_FRAC]; \
    end \
  endfunction