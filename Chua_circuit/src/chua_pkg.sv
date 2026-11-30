package chua_pkg;

  // Q8.24 Signed Fixed-Point Format: 1 sign bit, 7 integer bits, 24 fractional bits
  localparam int INT_BITS  = 8;
  localparam int FRAC_BITS = 24;
  localparam int WIDTH     = INT_BITS + FRAC_BITS;

  typedef logic signed [WIDTH-1:0] fp_t;
  typedef logic signed [(2*WIDTH)-1:0] fp_wide_t;

  // Helper function: Convert real value to Q8.24 fixed-point at elaboration time
  //real_to_fp --> used to convert floating points to fixed poitn(fp) 
  function automatic fp_t real_to_fp(input real val);
    return fp_t'(longint'(val * (2.0 ** FRAC_BITS)));
  endfunction

  // Helper function: Multiply two Q8.24 numbers and truncate back to Q8.24
  function automatic fp_t fp_mul(input fp_t a, input fp_t b);
    fp_wide_t prod;
    // ' --> converts into data type
    prod = fp_wide_t'(a) * fp_wide_t'(b);
    return fp_t'(prod >>> FRAC_BITS);
  endfunction

  // Discretization Timestep: dt = 1.0 us (1 MHz update rate)
  localparam real DT = 1.0e-6;

  // Circuit Component Values
  localparam real C1 = 4.6e-9;
  localparam real C2 = 47.0e-9;
  localparam real L1 = 8.5e-3;
  localparam real R6 = 1.6e3;

  // Chua Diode Piecewise-Linear Parameters
 //BP is diode/op-amp breakpoint voltage
  localparam fp_t BP         = real_to_fp(1.19);          // Breakpoint: +/- 1.19 V
  //GB -->outer negative slope GA --> inner negative slope
  localparam fp_t GB         = real_to_fp(-0.0005090);    // Outer slope: -0.509 mS
  localparam fp_t HALF_GA_GB = real_to_fp(-0.00016215);   // 0.5 * (Ga - Gb)

  // Integrator Step Gains
  localparam fp_t G_R6       = real_to_fp(1.0 / R6);      // 1 / 1.6k = 0.000625 S
  localparam fp_t DT_OVER_C1 = real_to_fp(DT / C1);       // 1us / 4.6nF = 217.3913
  localparam fp_t DT_OVER_C2 = real_to_fp(DT / C2);       // 1us / 47nF  = 21.2766
  localparam fp_t DT_OVER_L1 = real_to_fp(DT / L1);       // 1us / 8.5mH = 0.00011765

  // Non-zero initial seed for V1 (0.1 V) so oscillator starts without analog noise
  localparam fp_t V1_SEED    = real_to_fp(0.1);

endpackage : chua_pkg
