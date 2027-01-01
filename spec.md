# Systolic Array Spec

## 1. Parameters

- **N** (array size): default is 2 (2x2), can go up to 4 (4x4).
- **DATA_W** (input width): 4 bits.
- **ACC_W** (accumulator width): calculated from the other parameters so it grows on its own when they change.
  - `ACC_W = 2 * DATA_W + $clog2(N)`
  - `2 * DATA_W` is the width of one product, and `$clog2(N)` is the extra bits needed to add up N products.
  - For a 2x2 this is 9 bits, for a 4x4 it is 10 bits.
- `$clog2()` gives the ceiling of log base 2 of a number. It tells you the minimum number of bits needed to hold a value or index a set of items, so widths don't end up bigger than they need to be.
- Every width, counter size and address in the design has to come from these parameters, so nothing breaks when switching from 2x2 to 4x4.

## 2. Number format

- Inputs are **signed 4-bit**, from -8 to +7.
- I'm using signed because it is a better look and a better challenge than unsigned.

## 3. Dataflow

- **Output-stationary**: each result stays inside its own cell (PE).
- Each cell takes in the value from the left and the value from above, multiplies them, and adds the product to its own running sum. Then it passes the values on to the right and down.
- Once all the data has been shifted through, each cell holds its finished result, and a mux chooses which cell to read.

## 4. Getting data in

- A comes in from the **left** (each row of A goes into a row of the array). B comes in from the **top** (each column of B goes into a column).
- Data moves one whole number (4 bits) per cycle, not one bit at a time.
- Each clock cycle I send in one element of A and one element of B, using all 8 input pins:
  - A on `ui_in[3:0]`
  - B on `ui_in[7:4]`
- A and B have 4 elements each in a 2x2, so loading takes **4 clock cycles** (N x N).
- I will **load everything first, then compute**.
- I will do the **skewing on chip**.

### uio pins (control signals)

|      Pin        | Direction | 2x2 | 4x4 |
|-----------------|-----------|-----|-----|
| load            | input     | 1   | 1   |
| start           | input     | 1   | 1   |
| result select   | input     | 2   | 4   |
| byte select     | input     | 1   | 1   |
| done            | output    | 1   | 1   |
| **Total**       |           | 6   | 8   |

## 5. Getting results out

- Results are 9 bits for a 2x2, but there are only 8 output pins.
- I could use a uio pin as the 9th output bit for a 2x2, but a 4x4 would need 2 extra bits and that would push me past the 8 uio pins.
- So I'm using a **byte select** pin instead, so I can switch from a 2x2 to a 4x4 if I want.
- Each result is **sign-extended to 16 bits**, so the upper byte has the correct sign. The byte select then picks `[7:0]` or `[15:8]`.
- The **result select** bits pick which cell's result goes to the mux. That is `$clog2(N*N)` bits, so 2 bits for a 2x2.

## 6. Control FSM

- **States:** IDLE, LOAD, COMPUTE, READ.
  - IDLE: wait for data.
  - LOAD: take in the data.
  - COMPUTE: clear goes high for the first cycle, then the array runs until every cell is done.
  - READ: show the results.
- **Start:** the computation starts when the start flag goes from 0 to 1 for a cycle, telling the system all data is loaded and ready.
- **Done:** when all the data has been calculated, the done flag goes high.
- **Clearing:** on the first cycle of COMPUTE, clear sets each cell's sum to `a_in * b_in` instead of adding to the old sum. This drops the old result and starts the new one in the same cycle, so there is no extra clear cycle or state.
- **Compute cycles:** the counter decides how long the FSM stays in COMPUTE.
  - Formula: **3N - 2** cycles.
  - For a 2x2 that is 4 cycles: cell 1x1, then cells 1x1, 1x2, 2x1, then cells 1x2, 2x1, 2x2, then cell 2x2.

## 7. Clock, reset, size

- **Reset:** synchronous, because it is less glitch prone and easier to implement.
- **Clock target:** 50 MHz. If I have to slow it down to meet timing, I'll deal with it then.
- **Area:** a 2x2 should fit in 1 tile. Once I have the area report I'll see how a 4x4 fits; it will most likely need more than 1 tile.

## 8. Verification plan

- "Done and working" means the systolic array matches the expected result for every test case.
- Tests:
  - All zeros
  - All max values
  - Random seed
  - Positive and negative mix
  - All negative
  - Identity matrix (A x I = A)
  - Back-to-back runs, to make sure clear works

---

# PE Spec (one cell)

## Ports

| Port      | Direction | Width           | Signed  |
|-----------|-----------|-----------------|---------|
| `clk`     | input     | 1               |         |
| `rst_n`   | input     | 1               |         |
| `clear`   | input     | 1               |         |
| `a_in`    | input     | `[DATA_W-1:0]`  | yes     |
| `b_in`    | input     | `[DATA_W-1:0]`  | yes     |
| `a_out`   | output    | `[DATA_W-1:0]`  | yes     |
| `b_out`   | output    | `[DATA_W-1:0]`  | yes     |
| `acc`     | output    | `[ACC_W-1:0]`   | yes     |

## Parameters

- A parameter for `N` is needed because `ACC_W` is calculated from `N`.
- `parameter int N = 2;`
- `parameter int DATA_W = 4;`
- `localparam int ACC_W = 2 * DATA_W + $clog2(N);`
- `N` and `DATA_W` are `parameter` so the array module can set them. `ACC_W` is a `localparam` because it is always calculated.

## Behavior each clock

Priority from high to low: **rst_n → clear → normal operation**

- **Reset (`rst_n` low):** sets `a_out`, `b_out` and `acc` back to 0.
- **Clear:** sets `acc = a_in * b_in`, dropping the old sum and starting the new one. `a_out` and `b_out` still capture `a_in` and `b_in`, so data keeps flowing to the neighbors.
- **Normal operation:** adds `a_in * b_in` to `acc`, and captures `a_in` and `b_in` into `a_out` and `b_out`.
- The PE does not know about the array. The shifting happens because of how the PEs are wired together: one PE's `a_out` is the next PE's `a_in`, and one PE's `b_out` is the PE below's `b_in`.

# PE Test Plan

Each test starts its own clock and reset. Outputs are read after the
falling edge, so the non-blocking updates have landed.

| # | Test | What goes in | What should come out | Bug it catches |
|---|------|--------------|----------------------|----------------|
| 1 | Reset | Run a few cycles so the registers aren't 0, then `rst_n` low for one clock | `a_out`, `b_out` and `acc` are all 0 | A register missing from the reset branch |

| 2 | Accumulate | 3 x 4 with clear high, then 2 x 5 with clear low | `acc` = ___, then ___ | Products not being added to the running sum |

| 3 | Clear | Build up a sum, then 2 x 3 with clear high | `acc` = ___, old sum is gone | Old results leaking into the next run |

| 4 | Pass-through | Different values each clock, with clear low and with clear high | `a_out` and `b_out` match `a_in` and `b_in` one clock later | Data freezing during clear, or a and b swapped |

| 5 | Negative and max | Two products each of: -8 x -8, -8 x 7, 7 x 7 | `acc` = ___, ___, ___ | Sign mistakes, or `ACC_W` too small |

| 6 | Hold | Build up a sum, then drive 0 x 0 for a few clocks | `acc` stays the same | Sum changing when no data is coming in |

| 7 | Reset beats clear | `rst_n` low and clear high together, with nonzero inputs | `a_out`, `b_out` and `acc` are all 0 | Wrong priority order |

| 8 | Random | 1000 clocks of random `a_in`, `b_in` and clear, with a fixed seed | Matches a running sum kept in Python, checked every clock | Anything I didn't think of |

Note: `acc` is only sized for N products, so the random test never goes
more than N clocks without a clear.