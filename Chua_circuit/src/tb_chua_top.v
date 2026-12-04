`timescale 1ns / 1ps

module tb_chua_top;
  import chua_pkg::*;

  // 1 MHz sample clock (1000 ns period) matching DT = 1.0 us
  localparam realtime CLK_PERIOD = 1000.0;
  localparam int      NUM_STEPS  = 50_000; // 50 ms of simulated time

  logic clk;
  logic rst_n;
  logic en;
  fp_t  v1_out;
  fp_t  v2_out;
  fp_t  il_out;

  int   csv_fd;
  real  sim_time_ms;
  real  v1_real;
  real  v2_real;
  real  il_real;

  // Helper function: Convert Q8.24 fixed-point back to real for logging
  function automatic real fp_to_real(input fp_t val);
    return real'(val) / (2.0 ** FRAC_BITS);
  endfunction

  // Device Under Test (DUT)
  chua_top u_dut (
    .clk    (clk),
    .rst_n  (rst_n),
    .en     (en),
    .v1_out (v1_out),
    .v2_out (v2_out),
    .il_out (il_out)
  );

  // Clock generator
  initial begin
    clk = 1'b0;
    forever #(CLK_PERIOD / 2.0) clk = ~clk;
  end

  // Main stimulus and CSV logger
  initial begin
    // Optional VCD waveform dump for GTKWave / Verdi
    $dumpfile("chua_waves.vcd");
    $dumpvars(0, tb_chua_top);

    // Open CSV file and write header
    csv_fd = $fopen("chua_attractor.csv", "w");
    if (csv_fd == 0) begin
      $fatal(1, "ERROR: Could not open chua_attractor.csv for writing.");
    end
    $fwrite(csv_fd, "step,time_ms,V1,V2,IL\n");

    // Initialize and hold reset for 5 clock cycles
    rst_n = 1'b0;
    en    = 1'b0;
    repeat (5) @(posedge clk);

    // Release reset and enable integration
    @(negedge clk);
    rst_n = 1'b1;
    en    = 1'b1;

    // Run simulation and log each discrete timestep
    for (int step = 0; step < NUM_STEPS; step++) begin
      @(posedge clk);
      #1; // Sample 1 ns after clock edge so registered outputs have settled

      sim_time_ms = real'(step) * DT * 1.0e3;
      v1_real     = fp_to_real(v1_out);
      v2_real     = fp_to_real(v2_out);
      il_real     = fp_to_real(il_out);

      $fwrite(csv_fd, "%0d,%.6f,%.6f,%.6f,%.6f\n",
              step, sim_time_ms, v1_real, v2_real, il_real);

      // Guardrail: abort early if Forward Euler diverges
      if (v1_real > 50.0 || v1_real < -50.0 || v2_real > 50.0 || v2_real < -50.0) begin
        $display("WARNING: State diverged at step %0d (V1=%f, V2=%f). Reduce DT.",
                 step, v1_real, v2_real);
        break;
      end
    end

    $fclose(csv_fd);
    $display("Simulation complete. Logged data to chua_attractor.csv.");
    $finish;
  end

endmodule : tb_chua_top