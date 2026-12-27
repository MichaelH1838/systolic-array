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

| Pin | Direction | 2x2 | 4x4 |
|---|---|---|---|
| load | input | 1 | 1 |
| start | input | 1 | 1 |
| result select | input | 2 | 4 |
| byte select | input | 1 | 1 |
| done | output | 1 | 1 |
| **Total** | | **6** | **8** |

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
  - COMPUTE: clear goes high for one cycle at the start, setting sum = 0 in every cell, then the array runs until every cell is done.
  - READ: show the results.
- **Start:** the computation starts when the start flag goes from 0 to 1 for a cycle, telling the system all data is loaded and ready.
- **Done:** when all the data has been calculated, the done flag goes high.
- **Clearing:** the clear signal at the start of COMPUTE sets sum = 0 for all cells. This saves an extra state.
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