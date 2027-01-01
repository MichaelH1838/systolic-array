# ------------------------------------------------------------
# File:        test_pe.py
# Author:      Michael Harrington
# Description: cocotb tests for one processing element (pe.sv).
#              Drives the PE's inputs, then checks its outputs
#              against the expected values.
# Run with:    make   (from the test folder)
# ------------------------------------------------------------

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge
import random


# ---- Helpers ----

# Start the clock, hold reset for one clock, then release it.
# Every test calls this first so it never depends on the test before it.
async def start(dut):
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())   # 20 ns = 50 MHz
    dut.rst_n.value = 0
    dut.clear.value = 0
    dut.a_in.value = 0
    dut.b_in.value = 0
    await tick(dut)
    dut.rst_n.value = 1

# Wait a number of clocks. Ends on the falling edge, so the
# registers have already updated and are safe to read.
async def tick(dut, clocks=1):
    for i in range(clocks):
        await RisingEdge(dut.clk)
        await FallingEdge(dut.clk)


# ---- Tests ----

# Reset: all three registers should go back to 0
@cocotb.test()
async def test_reset(dut):
    await start(dut)

    # load nonzero values so there is something to reset
    dut.clear.value = 1
    dut.a_in.value = -5
    dut.b_in.value = 2
    await tick(dut)

    # set reset low (synchronous, so it needs a clock)
    dut.rst_n.value = 0
    await tick(dut)

    acc = dut.acc.value.to_signed()
    a_out = dut.a_out.value.to_signed()
    b_out = dut.b_out.value.to_signed()
    assert acc == 0, f"acc should be 0, got {acc}"
    assert a_out == 0, f"a_out should be 0, got {a_out}"
    assert b_out == 0, f"b_out should be 0, got {b_out}"

# Accumulate: products should add up in acc
@cocotb.test()
async def test_accumulate(dut):
    await start(dut)

    # first product starts the sum: 3 * 4 = 12
    dut.a_in.value = 3
    dut.b_in.value = 4
    dut.clear.value = 1
    await tick(dut)
    acc = dut.acc.value.to_signed()
    assert acc == 12, f"acc should be 12, got {acc}"

    # second product adds to it: 12 + 2 * 5 = 22
    dut.a_in.value = 2
    dut.b_in.value = 5
    dut.clear.value = 0
    await tick(dut)
    acc = dut.acc.value.to_signed()
    assert acc == 22, f"acc should be 22, got {acc}"

# Clear: the old sum should be dropped, not added to
@cocotb.test()
async def test_clear(dut):
    await start(dut)

    # build up an old sum
    dut.a_in.value = 3
    dut.b_in.value = 4
    dut.clear.value = 1
    await tick(dut)
    acc = dut.acc.value.to_signed()
    assert acc == 12, f"acc should be 12, got {acc}"

    # clear with new data: acc should only be 2 * 2 = 4
    await tick(dut)
    dut.a_in.value = 2
    dut.b_in.value = 2
    dut.clear.value = 1
    await tick(dut)
    acc = dut.acc.value.to_signed()
    assert acc == 4, f"acc should be 4, got {acc}"

# Pass-through: a_out and b_out should match a_in and b_in
@cocotb.test()
async def test_pass_through(dut):
    await start(dut)

    # first pair of values
    dut.a_in.value = 5
    dut.b_in.value = 6
    dut.clear.value = 0
    await tick(dut,2)
    dut.clear.value = 1
    await tick(dut)
    acc = dut.acc.value.to_signed()
    a_out = dut.a_out.value.to_signed()
    b_out = dut.b_out.value.to_signed()
    assert acc == 30, f"acc should be 30, got {acc}"
    assert a_out == 5, f"a_out should be 5, got {a_out}"
    assert b_out == 6, f"b_out should be 6, got {b_out}"

    # second pair, to show the outputs change with the inputs
    dut.a_in.value = 1
    dut.b_in.value = 2
    dut.clear.value = 0
    await tick(dut,2)
    dut.clear.value = 1
    await tick(dut)
    acc = dut.acc.value.to_signed()
    a_out = dut.a_out.value.to_signed()
    b_out = dut.b_out.value.to_signed()
    assert acc == 2, f"acc should be 2, got {acc}"
    assert a_out == 1, f"a_out should be 1, got {a_out}"
    assert b_out == 2, f"b_out should be 2, got {b_out}"

# Negative and max: checks the signed math and the ACC_W width
@cocotb.test()
async def test_negative_max(dut):
    await start(dut)

    # negative x negative, twice: 64 + 64 = 128 is the biggest sum for N = 2
    dut.a_in.value = -8
    dut.b_in.value = -8
    dut.clear.value = 1
    await tick(dut)
    acc = dut.acc.value.to_signed()
    assert acc == 64, f"acc should be 64, got {acc}"
    dut.a_in.value = -8
    dut.b_in.value = -8
    dut.clear.value = 0
    await tick(dut)
    acc = dut.acc.value.to_signed()
    assert acc == 128, f"acc should be 128, got {acc}"

    # negative x positive: the most negative product
    dut.a_in.value = -8
    dut.b_in.value = 7
    dut.clear.value = 1
    await tick(dut)
    acc = dut.acc.value.to_signed()
    assert acc == -56, f"acc should be -56, got {acc}"

    # positive x positive: both inputs at their max
    dut.a_in.value = 7
    dut.b_in.value = 7
    dut.clear.value = 1
    await tick(dut)
    acc = dut.acc.value.to_signed()
    assert acc == 49, f"acc should be 49, got {acc}"

# Hold: acc should not change when the inputs are 0
@cocotb.test()
async def test_hold(dut):
    await start(dut)

    # build up a sum: 25 + 12 + 3 = 40
    dut.a_in.value = 5
    dut.b_in.value = 5
    dut.clear.value = 1

    await tick(dut)
    dut.a_in.value = 2
    dut.b_in.value = 6
    dut.clear.value = 0

    await tick(dut)
    dut.a_in.value = 3
    dut.b_in.value = 1

    # drive zeros for two clocks
    await tick(dut)
    dut.a_in.value = 0
    dut.b_in.value = 0

    await tick(dut)
    dut.a_in.value = 0
    dut.b_in.value = 0

    # the sum should still be there
    await tick(dut)
    acc = dut.acc.value.to_signed()
    assert acc == 40, f"acc should be 40, got {acc}"

# Reset beats clear: if both are on, reset should win
@cocotb.test()
async def test_reset_beat_clear(dut):
    await start(dut)

    # load a nonzero value
    await tick(dut)
    dut.a_in.value = 3
    dut.b_in.value = 1
    dut.clear.value = 1

    # turn on reset and clear together
    await tick(dut)
    dut.clear.value = 1
    dut.rst_n.value = 0

    # reset wins, so acc is 0 and not 3
    await tick(dut)
    acc = dut.acc.value.to_signed()
    assert acc == 0, f"acc should be 0, got {acc}"

# Random: 1000 clocks of random inputs, checked every clock
@cocotb.test()
async def test_random(dut):
    random.seed(1)    # same "random" numbers every run, so bugs are repeatable
    N = int(dut.N.value)
    count = 0         # products added since the last clear
    expected = 0      # what acc should be (my own model of the PE)
    await start(dut)

    for i in range(1000):

        # 1. pick random inputs (signed 4-bit: -8 to +7)
        clear = random.randint(0,1)
        a = random.randint(-8,7)
        b = random.randint(-8,7)

        # 2. update the model the same way the PE should
        if(count < N and clear == 0):
            count = count + 1
            expected = expected + a * b     # normal: add to the sum
        else:
            count = 1                       # the clear clock adds a product too
            clear = 1                       # force a clear after N products
            expected = a * b                # clear: start a new sum

        # 3. drive the PE with the same inputs
        dut.clear.value = clear
        dut.a_in.value = a
        dut.b_in.value = b

        await tick(dut)

        # 4. compare the PE to the model
        acc = dut.acc.value.to_signed()
        a_out = dut.a_out.value.to_signed()
        b_out = dut.b_out.value.to_signed()
        assert acc == expected, f"acc should be {expected}, got {acc}"
        assert a_out == a, f"a_out should be {a}, got {a_out}"
        assert b_out == b, f"b_out should be {b}, got {b_out}"
