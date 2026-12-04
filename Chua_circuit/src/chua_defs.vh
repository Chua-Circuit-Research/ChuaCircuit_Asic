`timescale 1ns/1ps

`define FP_WIDTH 16
`define FP_FRAC  12

`define CHUA_PKG_ITEMS \
  localparam signed [`FP_WIDTH-1:0] BP         = 16'sh1000; \
  localparam signed [`FP_WIDTH-1:0] GB         = -16'sh0B6D; \
  localparam signed [`FP_WIDTH-1:0] HALF_GA_GB = -16'sh036E; \
  localparam signed [`FP_WIDTH-1:0] G_R6       = 16'sh1000; \
  localparam signed [`FP_WIDTH-1:0] DT_OVER_C1 = 16'sh00C0; \
  localparam signed [`FP_WIDTH-1:0] DT_OVER_C2 = 16'sh0014; \
  localparam signed [`FP_WIDTH-1:0] DT_OVER_L1 = 16'sh012D; \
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