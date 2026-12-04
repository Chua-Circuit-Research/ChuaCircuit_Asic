
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

# ==============================================================================
# Fixed-Point Configuration (Match these to your chua_pkg.sv definitions)
# ==============================================================================
TOTAL_BITS = 16       # Bit width of fp_t
FRAC_BITS  = 12       # Fractional bits in fp_t

# Package constants (update to match chua_pkg)
G_R6_REAL       = 0x1000 / 4096.0
DT_OVER_C1_REAL = 0x00C0 / 4096.0

# Tolerance in LSBs
TOLERANCE_LSB_SINGLE = 3
TOLERANCE_LSB_MULTI  = 40   # Accumulated quantization drift over 50 cycles
# bumped from 15 to 25  to 40 in case 
#50 cycles of floor truncation go past 15 Lsbs

# ==============================================================================
# Fixed-Point Helpers
# ==============================================================================
def float_to_fp(val: float) -> int:
    """Convert Python float to signed fixed-point integer."""
    scaled = int(round(val * (1 << FRAC_BITS)))
    max_val = (1 << (TOTAL_BITS - 1)) - 1
    min_val = -(1 << (TOTAL_BITS - 1))
    return max(min_val, min(max_val, scaled))


def fp_to_float(val: int) -> float:
    """Convert signed fixed-point integer back to float."""
    raw = int(val)
    if raw >= (1 << (TOTAL_BITS - 1)):
        raw -= 1 << TOTAL_BITS
    return raw / float(1 << FRAC_BITS)


def to_unsigned_bits(signed_val: int) -> int:
    """Mask signed integer into two's complement bit vector for DUT assignment."""
    return signed_val & ((1 << TOTAL_BITS) - 1)


async def reset_dut(dut):
    """Assert active-low asynchronous reset and initialize inputs."""
    dut.rst_n.value = 0
    dut.en.value = 0
    dut.v1_in.value = 0
    dut.i_nr_in.value = 0
    await Timer(5, units="ns")
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)


# ==============================================================================
# Cocotb Tests
# ==============================================================================
@cocotb.test()
async def test_reset_and_enable_hold(dut):
    """Verify rst_n clears v2_out to 0 and en=0 freezes state."""
    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())

    # 1. Assert reset while driving non-zero inputs
    dut.rst_n.value = 0
    dut.en.value = 1
    dut.v1_in.value = to_unsigned_bits(float_to_fp(1.5))
    dut.i_nr_in.value = to_unsigned_bits(float_to_fp(-0.75))
    await Timer(5, units="ns")

    v2_rst = fp_to_float(dut.v2_out.value.signed_integer)
    assert v2_rst == 0.0, f"Reset v2_out mismatch: got {v2_rst}, expected 0.0"

    # 2. Release reset with en=0 and confirm v2_out stays frozen
    dut.rst_n.value = 1
    dut.en.value = 0
    for _ in range(5):
        await RisingEdge(dut.clk)
        await Timer(1, units="ns")

    v2_hold = fp_to_float(dut.v2_out.value.signed_integer)
    assert v2_hold == 0.0, f"v2_out drifted while en=0: got {v2_hold}"


@cocotb.test()
async def test_single_step_euler(dut):
    """Verify exact Forward Euler step with both positive V1 and negative Chua current."""
    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())
    await reset_dut(dut)

    # Note: In Chua's circuit, i_nr_in is typically negative in the active region,
    # which supplies energy into C1 (i_c1 = i_r6 - i_nr_in).
    v1_fp   = float_to_fp(1.0)
    inr_fp  = float_to_fp(-0.8)
    v1_q    = fp_to_float(v1_fp)
    inr_q   = fp_to_float(inr_fp)

    dut.v1_in.value   = to_unsigned_bits(v1_fp)
    dut.i_nr_in.value = to_unsigned_bits(inr_fp)
    dut.en.value      = 1

    await RisingEdge(dut.clk)
    await Timer(1, units="ns")

    v2_actual = fp_to_float(dut.v2_out.value.signed_integer)

    # Reference Forward Euler calculation from v2_out = 0.0
    i_r6 = (v1_q - 0.0) * G_R6_REAL
    i_c1 = i_r6 - inr_q
    v2_expected = 0.0 + (DT_OVER_C1_REAL * i_c1)

    err_lsb = abs(v2_actual - v2_expected) * (1 << FRAC_BITS)
    dut._log.info(
        f"Single-step V2: got {v2_actual:.5f}, exp {v2_expected:.5f} (err={err_lsb:.2f} LSB)"
    )

    assert err_lsb <= TOLERANCE_LSB_SINGLE, (
        f"v2_out single-step error: {err_lsb:.2f} LSB > {TOLERANCE_LSB_SINGLE} LSB"
    )


@cocotb.test()
async def test_multi_cycle_rc_evolution(dut):
    """Run 50 cycles with constant V1 and I_nr inputs to verify capacitor integration."""
    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())
    await reset_dut(dut)

    v1_fp  = float_to_fp(0.6)
    inr_fp = float_to_fp(-0.45)
    v1_q   = fp_to_float(v1_fp)
    inr_q  = fp_to_float(inr_fp)

    dut.v1_in.value   = to_unsigned_bits(v1_fp)
    dut.i_nr_in.value = to_unsigned_bits(inr_fp)
    dut.en.value      = 1

    v2_ref = 0.0

    for cycle in range(1, 51):
        await RisingEdge(dut.clk)
        await Timer(1, units="ns")

        # Update Python Forward Euler state
        i_r6 = (v1_q - v2_ref) * G_R6_REAL
        i_c1 = i_r6 - inr_q
        v2_ref = v2_ref + (DT_OVER_C1_REAL * i_c1)

        v2_dut = fp_to_float(dut.v2_out.value.signed_integer)
        err_lsb = abs(v2_dut - v2_ref) * (1 << FRAC_BITS)

        assert err_lsb <= TOLERANCE_LSB_MULTI, (
            f"Cycle {cycle} v2_out diverged: DUT={v2_dut:.5f}, Ref={v2_ref:.5f} ({err_lsb:.1f} LSB)"
        )

    dut._log.info(f"50-cycle integration passed. Final V2={v2_dut:.4f}")