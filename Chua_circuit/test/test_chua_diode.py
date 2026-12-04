
import cocotb
from cocotb.triggers import Timer

# ==============================================================================
# Fixed-Point Configuration (Match these to your chua_pkg.sv definitions)
# ==============================================================================
TOTAL_BITS = 16       # Bit width of fp_t (e.g., 16 for Q4.12 or 32 for Q8.24)
FRAC_BITS  = 12       # Number of fractional bits in fp_t

# Standard Chua's circuit normalized parameters (update to match chua_pkg)
BP_REAL         = 0x1000 / 4096.0
GB_REAL         = -0x0B6D / 4096.0                  # -0.714111 (-5/7)
HALF_GA_GB_REAL = -0x036E / 4096.0                  # -0.214355
GA_REAL         = GB_REAL + (2.0 * HALF_GA_GB_REAL) # -1.142822 (-8/7)


# Tolerance in LSBs (accounts for fixed-point truncation/rounding differences)
TOLERANCE_LSB = 3
#have to use a tolerance of 3 LSBs 
#because the DUT uses truncation instead of 
#rounding, which can introduce a small 
#error in the output current calculation.


# ==============================================================================
# Fixed-Point Conversion Helpers
# ==============================================================================
def float_to_fp(val: float) -> int:
    """Convert a Python float to a signed fixed-point integer representation."""
    scaled = int(round(val * (1 << FRAC_BITS)))
    max_val = (1 << (TOTAL_BITS - 1)) - 1
    min_val = -(1 << (TOTAL_BITS - 1))
    return max(min_val, min(max_val, scaled))


def fp_to_float(val: int) -> float:
    """Convert a signed fixed-point integer (or LogicArray) back to float."""
    raw = int(val)
    if raw >= (1 << (TOTAL_BITS - 1)):
        raw -= 1 << TOTAL_BITS
    return raw / float(1 << FRAC_BITS)


def to_unsigned_bits(signed_val: int) -> int:
    """Mask signed integer into two's complement bit vector for DUT assignment."""
    return signed_val & ((1 << TOTAL_BITS) - 1)


def expected_chua_current(v2: float) -> float:
    """Reference model: g(V2) = Gb*V2 + 0.5*(Ga - Gb)*(|V2 + Bp| - |V2 - Bp|)"""
    return (GB_REAL * v2) + HALF_GA_GB_REAL * (abs(v2 + BP_REAL) - abs(v2 - BP_REAL))


# ==============================================================================
# Cocotb Tests
# ==============================================================================
@cocotb.test()
async def test_chua_diode_key_points(dut):
    """Verify specific operating points: zero, breakpoints (+/-Bp), and outer slopes."""
    test_voltages = [
        -2.5,           # Outer negative region (v2 < -Bp)
        -BP_REAL,       # Negative breakpoint (v2 == -Bp)
        -0.5 * BP_REAL, # Inner negative region (-Bp < v2 < 0)
        0.0,            # Origin (should yield 0.0)
        0.5 * BP_REAL,  # Inner positive region (0 < v2 < Bp)
        BP_REAL,        # Positive breakpoint (v2 == Bp)
        2.5,            # Outer positive region (v2 > Bp)
    ]

    for v2 in test_voltages:
        v2_fp = float_to_fp(v2)
        dut.v2_in.value = to_unsigned_bits(v2_fp)

        # Wait 1 ns for combinational logic to settle
        await Timer(1, units="ns")

        actual_i = fp_to_float(dut.i_nr_out.value.signed_integer)
        # Compute expected value using the quantized input voltage
        quantized_v2 = fp_to_float(v2_fp)
        expected_i = expected_chua_current(quantized_v2)

        error_lsb = abs(actual_i - expected_i) * (1 << FRAC_BITS)
        dut._log.info(
            f"V2={quantized_v2:+.4f} | DUT I_nr={actual_i:+.5f} | "
            f"Exp I_nr={expected_i:+.5f} | Err={error_lsb:.2f} LSB"
        )

        assert error_lsb <= TOLERANCE_LSB, (
            f"Mismatch at V2={quantized_v2}: got {actual_i}, expected {expected_i} "
            f"(error {error_lsb:.2f} LSB > {TOLERANCE_LSB} LSB)"
        )


@cocotb.test()
async def test_chua_diode_sweep(dut):
    """Sweep across the full piecewise-linear characteristic and verify odd symmetry."""
    num_steps = 100
    v_min, v_max = -3.0, 3.0
    step = (v_max - v_min) / num_steps

    for i in range(num_steps + 1):
        v2 = v_min + i * step
        v2_fp = float_to_fp(v2)
        quantized_v2 = fp_to_float(v2_fp)

        # Drive +V2
        dut.v2_in.value = to_unsigned_bits(v2_fp)
        await Timer(1, units="ns")
        i_pos = fp_to_float(dut.i_nr_out.value.signed_integer)

        # Check against mathematical model
        expected_i = expected_chua_current(quantized_v2)
        error_lsb = abs(i_pos - expected_i) * (1 << FRAC_BITS)
        assert error_lsb <= TOLERANCE_LSB, (
            f"Sweep failure at V2={quantized_v2:.4f}: "
            f"got {i_pos:.5f}, expected {expected_i:.5f}"
        )

        # Drive -V2 to verify odd symmetry: g(-V2) == -g(V2)
        dut.v2_in.value = to_unsigned_bits(-v2_fp)
        await Timer(1, units="ns")
        i_neg = fp_to_float(dut.i_nr_out.value.signed_integer)

        symmetry_err_lsb = abs(i_pos + i_neg) * (1 << FRAC_BITS)
        assert symmetry_err_lsb <= 2, (
            f"Odd symmetry broken at V2=+/-{quantized_v2:.4f}: "
            f"g(+V2)={i_pos:.5f}, g(-V2)={i_neg:.5f}"
        )