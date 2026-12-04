import csv
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

TOTAL_BITS = 16
FRAC_BITS  = 12

# Exact float equivalents of the hex constants in src/chua_defs.vh
BP_REAL         = 0x1000 / 4096.0
GB_REAL         = -0x0B6D / 4096.0
HALF_GA_GB_REAL = -0x036E / 4096.0
G_R6_REAL       = 0x1000 / 4096.0
DT_OVER_C1_REAL = 0x00C0 / 4096.0
DT_OVER_C2_REAL = 0x0014 / 4096.0
DT_OVER_L1_REAL = 0x012D / 4096.0
V1_SEED_REAL    = 0x019A / 4096.0

TOLERANCE_LSB_SHORT = 5
MAX_BOUND_VOLTS     = 7.9


def float_to_fp(val: float) -> int:
    scaled = int(round(val * (1 << FRAC_BITS)))
    max_val = (1 << (TOTAL_BITS - 1)) - 1
    min_val = -(1 << (TOTAL_BITS - 1))
    return max(min_val, min(max_val, scaled))


def fp_to_float(val: int) -> float:
    raw = int(val)
    if raw >= (1 << (TOTAL_BITS - 1)):
        raw -= 1 << TOTAL_BITS
    return raw / float(1 << FRAC_BITS)


def fp_mul_ref(a: float, b: float) -> float:
    """Bit-accurate replica of Verilog fp_mul truncation."""
    a_fp = float_to_fp(a)
    b_fp = float_to_fp(b)
    prod = (a_fp * b_fp) >> FRAC_BITS
    return fp_to_float(prod)


async def reset_dut(dut):
    dut.rst_n.value = 0
    dut.en.value = 0
    await Timer(5, units="ns")
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)


def step_chua_reference(v1: float, v2: float, il: float):
    abs_diff = abs(v2 + BP_REAL) - abs(v2 - BP_REAL)
    i_nr = fp_mul_ref(GB_REAL, v2) + fp_mul_ref(HALF_GA_GB_REAL, abs_diff)

    i_r6_v1 = fp_mul_ref((v2 - v1), G_R6_REAL)
    i_r6_v2 = fp_mul_ref((v1 - v2), G_R6_REAL)

    dv1 = fp_mul_ref(DT_OVER_C2_REAL, (i_r6_v1 - il))
    dil = fp_mul_ref(DT_OVER_L1_REAL, v1)
    dv2 = fp_mul_ref(DT_OVER_C1_REAL, (i_r6_v2 - i_nr))

    return (v1 + dv1), (v2 + dv2), (il + dil)


@cocotb.test()
async def test_closed_loop_short_lockstep(dut):
    """Verify bit-accurate closed-loop coupling over 100 cycles."""
    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())
    await reset_dut(dut)

    v1_ref = fp_to_float(float_to_fp(V1_SEED_REAL))
    v2_ref = 0.0
    il_ref = 0.0

    dut.en.value = 1

    for cycle in range(1, 101):
        await RisingEdge(dut.clk)
        await Timer(1, units="ns")

        v1_ref, v2_ref, il_ref = step_chua_reference(v1_ref, v2_ref, il_ref)

        v1_dut = fp_to_float(dut.v1_out.value.signed_integer)
        v2_dut = fp_to_float(dut.v2_out.value.signed_integer)
        il_dut = fp_to_float(dut.il_out.value.signed_integer)

        err_v1 = abs(v1_dut - v1_ref) * (1 << FRAC_BITS)
        err_v2 = abs(v2_dut - v2_ref) * (1 << FRAC_BITS)
        err_il = abs(il_dut - il_ref) * (1 << FRAC_BITS)

        assert err_v1 <= TOLERANCE_LSB_SHORT, f"Cycle {cycle} V1 error: {err_v1:.1f} LSB"
        assert err_v2 <= TOLERANCE_LSB_SHORT, f"Cycle {cycle} V2 error: {err_v2:.1f} LSB"
        assert err_il <= TOLERANCE_LSB_SHORT, f"Cycle {cycle} IL error: {err_il:.1f} LSB"

    dut._log.info(f"100-cycle lockstep passed | V1={v1_dut:+.4f}, V2={v2_dut:+.4f}, IL={il_dut:+.4f}")


@cocotb.test()
async def test_double_scroll_attractor(dut):
    """Run 40,000 cycles to verify bounded double-scroll oscillation."""
    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())
    await reset_dut(dut)

    dut.en.value = 1

    v1_trace, v2_trace, il_trace = [], [], []
    zero_crossings_v2 = 0
    prev_v2 = 0.0

    for cycle in range(40000):
        await RisingEdge(dut.clk)
        await Timer(1, units="ns")

        v1 = fp_to_float(dut.v1_out.value.signed_integer)
        v2 = fp_to_float(dut.v2_out.value.signed_integer)
        il = fp_to_float(dut.il_out.value.signed_integer)

        v1_trace.append(v1)
        v2_trace.append(v2)
        il_trace.append(il)

        assert abs(v1) < MAX_BOUND_VOLTS, f"V1 overflow at cycle {cycle}: {v1}"
        assert abs(v2) < MAX_BOUND_VOLTS, f"V2 overflow at cycle {cycle}: {v2}"
        assert abs(il) < MAX_BOUND_VOLTS, f"IL overflow at cycle {cycle}: {il}"

        if (prev_v2 < 0.0 and v2 >= 0.0) or (prev_v2 > 0.0 and v2 <= 0.0):
            zero_crossings_v2 += 1
        prev_v2 = v2

    with open("chua_trajectory.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["cycle", "v1", "v2", "il"])
        for idx, (v1, v2, il) in enumerate(zip(v1_trace, v2_trace, il_trace)):
            writer.writerow([idx, v1, v2, il])

    v2_min, v2_max = min(v2_trace), max(v2_trace)
    dut._log.info(
        f"40,000-cycle run complete | V2 range: [{v2_min:+.3f}, {v2_max:+.3f}] | "
        f"V2 zero crossings: {zero_crossings_v2}"
    )

    assert (v2_max - v2_min) > 0.5, f"Oscillation collapsed: V2 span only {v2_max - v2_min:.4f}"
    assert zero_crossings_v2 >= 10, f"Expected double-scroll switching, got {zero_crossings_v2} crossings"