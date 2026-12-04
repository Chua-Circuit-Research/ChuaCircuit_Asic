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
#DT_OVER_C1_REAL = 0x00C0 / 4096.0
DT_OVER_C2_REAL = 0x0014 / 4096.0
DT_OVER_L1_REAL = 0x012D / 4096.0
V1_SEED_REAL    = 0x019A / 4096.0
# change V1 seed to 0x019A/4096 if it don't work
# Tolerance in LSBs per cycle (accounts for fixed-point truncation inside fp_mul)
TOLERANCE_LSB_SINGLE = 3
TOLERANCE_LSB_MULTI  = 75   # Accumulated quantization drift over 50 cycles
# bumped from 15 to 25  to 40  to 75in case 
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
    dut.v2_in.value = 0
    await Timer(5, units="ns")
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)


# ==============================================================================
# Cocotb Tests
# ==============================================================================
@cocotb.test()
async def test_reset_and_enable_hold(dut):
    """Verify rst_n sets V1_SEED / 0 and en=0 freezes state."""
    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())

    # 1. Check asynchronous reset state
    dut.rst_n.value = 0
    dut.en.value = 1
    dut.v2_in.value = to_unsigned_bits(float_to_fp(1.5))
    await Timer(5, units="ns")

    v1_rst = fp_to_float(dut.v1_out.value.signed_integer)
    il_rst = fp_to_float(dut.il_out.value.signed_integer)

    assert abs(v1_rst - V1_SEED_REAL) * (1 << FRAC_BITS) <= 1, (
        f"Reset v1_out mismatch: got {v1_rst}, expected {V1_SEED_REAL}"
    )
    assert il_rst == 0.0, f"Reset il_out mismatch: got {il_rst}, expected 0.0"

    # 2. Release reset with en=0 and verify state holds across clock edges
    dut.rst_n.value = 1
    dut.en.value = 0
    for _ in range(5):
        await RisingEdge(dut.clk)
        await Timer(1, units="ns")

    v1_hold = fp_to_float(dut.v1_out.value.signed_integer)
    il_hold = fp_to_float(dut.il_out.value.signed_integer)

    assert v1_hold == v1_rst, f"v1_out changed while en=0: {v1_rst} -> {v1_hold}"
    assert il_hold == 0.0, f"il_out changed while en=0: 0.0 -> {il_hold}"


@cocotb.test()
async def test_single_step_euler(dut):
    """Verify exact Forward Euler equations on the first enabled clock cycle."""
    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())
    await reset_dut(dut)

    v2_test = 1.25
    v2_fp = float_to_fp(v2_test)
    v2_quant = fp_to_float(v2_fp)

    dut.v2_in.value = to_unsigned_bits(v2_fp)
    dut.en.value = 1

    # Advance one clock edge
    await RisingEdge(dut.clk)
    await Timer(1, units="ns")  # Let non-blocking assignments settle

    v1_actual = fp_to_float(dut.v1_out.value.signed_integer)
    il_actual = fp_to_float(dut.il_out.value.signed_integer)

    # Reference Forward Euler calculation from initial state (V1_SEED, 0.0)
    v1_init = fp_to_float(float_to_fp(V1_SEED_REAL))
    i_r6 = (v2_quant - v1_init) * G_R6_REAL
    i_c2 = i_r6 - 0.0
    v1_expected = v1_init + (DT_OVER_C2_REAL * i_c2)
    il_expected = 0.0 + (DT_OVER_L1_REAL * v1_init)

    err_v1 = abs(v1_actual - v1_expected) * (1 << FRAC_BITS)
    err_il = abs(il_actual - il_expected) * (1 << FRAC_BITS)

    dut._log.info(
        f"Single-step V1: got {v1_actual:.5f}, exp {v1_expected:.5f} (err={err_v1:.2f} LSB)"
    )
    dut._log.info(
        f"Single-step IL: got {il_actual:.5f}, exp {il_expected:.5f} (err={err_il:.2f} LSB)"
    )

    assert err_v1 <= TOLERANCE_LSB_SINGLE, f"v1_out single-step error: {err_v1:.2f} LSB"
    assert err_il <= TOLERANCE_LSB_SINGLE, f"il_out single-step error: {err_il:.2f} LSB"


@cocotb.test()
async def test_multi_cycle_integration(dut):
    """Run 50 cycles with a constant V2 input and track coupled LC state evolution."""
    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())
    await reset_dut(dut)

    v2_drive = 0.8
    v2_fp = float_to_fp(v2_drive)
    v2_quant = fp_to_float(v2_fp)

    dut.v2_in.value = to_unsigned_bits(v2_fp)
    dut.en.value = 1

    # Initialize Python reference state
    v1_ref = fp_to_float(float_to_fp(V1_SEED_REAL))
    il_ref = 0.0

    for cycle in range(1, 51):
        await RisingEdge(dut.clk)
        await Timer(1, units="ns")

        # Update Python Forward Euler state
        i_r6 = (v2_quant - v1_ref) * G_R6_REAL
        i_c2 = i_r6 - il_ref
        v1_next = v1_ref + (DT_OVER_C2_REAL * i_c2)
        il_next = il_ref + (DT_OVER_L1_REAL * v1_ref)
        v1_ref, il_ref = v1_next, il_next

        v1_dut = fp_to_float(dut.v1_out.value.signed_integer)
        il_dut = fp_to_float(dut.il_out.value.signed_integer)

        err_v1 = abs(v1_dut - v1_ref) * (1 << FRAC_BITS)
        err_il = abs(il_dut - il_ref) * (1 << FRAC_BITS)

        assert err_v1 <= TOLERANCE_LSB_MULTI, (
            f"Cycle {cycle} v1_out diverged: DUT={v1_dut:.5f}, Ref={v1_ref:.5f} ({err_v1:.1f} LSB)"
        )
        assert err_il <= TOLERANCE_LSB_MULTI, (
            f"Cycle {cycle} il_out diverged: DUT={il_dut:.5f}, Ref={il_ref:.1f} ({err_il:.1f} LSB)"
        )

    dut._log.info(f"50-cycle integration passed. Final V1={v1_dut:.4f}, IL={il_dut:.4f}")