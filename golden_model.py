# Golden model for the systolic array
# Simulates the chip one clock cycle at a time in Python, then checks it against numpy.

import numpy as np
import math

np.random.seed(1)    # same "random" numbers every run, so bugs are repeatable

# ---- Parameters (match spec.md) ----
N = 2                # default array size (each test below picks its own size)
DATA_W = 4           # input width in bits (signed, -8 to +7)
NUM_TESTS = 1000     # how many random tests to run per array size


# ---- The fake chip ----
# Takes two NxN matrices and returns what the systolic array would compute.
def run_array(A, B):
    N = A.shape[0]                          # array size comes from the input matrix

    acc = np.zeros((N, N), dtype=int)       # each PE's running sum
    a_reg = np.zeros((N, N), dtype=int)     # A value each PE is holding, to pass RIGHT next cycle
    b_reg = np.zeros((N, N), dtype=int)     # B value each PE is holding, to pass DOWN next cycle

    # Run for 3N-2 clock cycles (from the spec)
    for t in range(3*N - 2):
        # Next-cycle register values. Every PE writes here first, then they all
        # update together at the end of the cycle (like non-blocking <= in Verilog).
        new_a = np.zeros((N, N), dtype=int)
        new_b = np.zeros((N, N), dtype=int)

        # Visit every PE in the grid (row i, column j)
        for i in range(N):
            for j in range(N):

                # 1. Get the A value coming into this PE
                if j == 0:
                    # Left edge: value comes from matrix A, skewed by row
                    k = t - i                   # which element of row i enters at cycle t
                    if (k >= 0 and k < N):
                        a_in = A[i][k]
                    else:
                        a_in = 0                # row hasn't started yet, or is already done
                else:
                    a_in = a_reg[i][j-1]        # value held by the PE to the LEFT

                # 2. Get the B value coming into this PE
                k = t - j                       # which element of column j enters at cycle t
                if i == 0:
                    # Top edge: value comes from matrix B, skewed by column
                    if (k >= 0 and k < N):
                        b_in = B[k][j]
                    else:
                        b_in = 0                # column hasn't started yet, or is already done
                else:
                    b_in = b_reg[i-1][j]        # value held by the PE ABOVE

                # 3. Multiply and add to this PE's running sum
                acc[i][j] += a_in * b_in

                # 4. Hold the values so the neighbors can use them next cycle
                new_a[i][j] = a_in
                new_b[i][j] = b_in

        # Clock edge: all registers update at the same time
        a_reg = new_a
        b_reg = new_b

    return acc                                  # final results, one per PE


# ---- Checker ----
# Compares the fake chip to numpy's answer. Returns True on pass, False on fail.
# loud=False hides the "Pass" lines (used for the big random loop). Fails always print.
def check(name, A, B, loud=True):
    N = A.shape[0]
    C_ref = A @ B                       # correct answer from numpy (matrix multiply)
    result = run_array(A, B)            # what the fake chip got

    # Make sure every result fits in ACC_W signed bits (proves the width formula)
    ACC_W = math.ceil(math.log2(N)) + 2 * DATA_W
    if (result.min() < -2**(ACC_W-1) or result.max() > 2**(ACC_W-1) - 1):
        print("Fail. Out of ACC_W bounds!")
        return False

    # Compare the chip's answer to the correct answer
    if (np.array_equal(C_ref, result)):
        if (loud):
            print(name, " Pass")
        return True
    else:
        print(name, " Fail")
        print("Array C_ref:")
        print(C_ref)
        print("Array acc:")
        print(result)
        return False


# ---- Test suite ----
# Runs every test case from the spec for one array size N.
def run_all_tests(N):
    print("---Array size: ", N, "---")

    # Stepper example: counting numbers, shifted down so they stay in -8 to +7
    A = np.arange(0-(2**(DATA_W-1)), (N**2)-(2**(DATA_W-1)), dtype=int)
    A = np.reshape(A, (N, N))
    B = np.arange(0-(2**(DATA_W-1)), (N**2)-(2**(DATA_W-1)), dtype=int)
    B = np.reshape(B, (N, N))
    check("Stepper example", A, B)

    # All zeros: basic sanity check
    A = np.zeros((N, N), dtype=int)
    B = np.zeros((N, N), dtype=int)
    check("Zero example", A, B)

    # All max positive: every input is +7
    A = np.full((N, N), 7)
    B = np.full((N, N), 7)
    check("Max + example", A, B)

    # All max negative: -8 x -8 is the biggest product, so this pushes ACC_W the hardest
    A = np.full((N, N), -8)
    B = np.full((N, N), -8)
    check("Max - example", A, B)

    # Most negative result: -8 x +7 everywhere
    A = np.full((N, N), -8)
    B = np.full((N, N), 7)
    check("Max +/- example", A, B)

    # All negative random: catches sign mistakes
    A = np.random.randint(-2**(DATA_W-1), 0, size=(N, N))
    B = np.random.randint(-2**(DATA_W-1), 0, size=(N, N))
    check("Random - example", A, B)

    # Identity: A x I should equal A
    A = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
    B = np.eye(N, N, dtype=int)
    check("ID matrix example", A, B)

    # Random: NUM_TESTS random matrices, only print the summary
    passes = 0
    for i in range(NUM_TESTS):
        A = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
        B = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
        passes = passes + check("1,000 random example", A, B, False)   # True counts as 1
    if (passes == NUM_TESTS):
        print(NUM_TESTS, " random example. Pass: ", passes, "/", NUM_TESTS)
    else:
        print(NUM_TESTS, " random example. Fail: ", passes, "/", NUM_TESTS)

    # Back-to-back: needs real registers that keep their value between runs,
    # so this gets tested in cocotb (it checks the clear signal)
    #A = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
    #B = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
    #A = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
    #B = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
    #check("Back-to-back example", A, B)


# ---- Run everything ----
if __name__ == "__main__":
    run_all_tests(2)
    run_all_tests(3)
    run_all_tests(4)