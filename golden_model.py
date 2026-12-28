# Golden model for matrix operations
import numpy as np
np.random.seed(1)
N = 2
DATA_W = 4
passes = 0
NUM_TESTS = 1000
def run_array(A, B):
    acc = np.zeros((N, N), dtype=int)
    # a_reg is for multiples shifted from left to right
    a_reg = np.zeros((N, N), dtype=int)
    # b_reg is for multiples shifted from top to bottom
    b_reg = np.zeros((N, N), dtype=int)
    for t in range(3*N - 2):
        new_a = np.zeros((N, N), dtype=int)   # next-cycle values (non-blocking trick)
        new_b = np.zeros((N, N), dtype=int)
        for i in range(N):
            for j in range(N):
                # 1. incoming a for this PE
                if j == 0:
                    k = t - i
                    if (k>=0 and k < N):
                        a_in = A[i][k]   # skewed input for row i at cycle t (0 if nothing yet)
                    else:
                        a_in = 0
                else:
                    a_in = a_reg[i][j-1]   # value held by the PE to the LEFT
                # 2. incoming b for this PE
                k = t - j
                if i == 0:
                    if (k>=0 and k < N):
                        b_in = B[k][j]   # skewed input for column j at cycle t
                    else:
                        b_in = 0
                else:
                    b_in = b_reg[i-1][j]   # value held by the PE ABOVE
                # 3. multiply and accumulate
                acc[i][j] += a_in * b_in
                # 4. hold the values for the next cycle
                new_a[i][j] = a_in
                new_b[i][j] = b_in
        a_reg = new_a      # all flops update together, like a clock edge
        b_reg = new_b    
    return acc

def check(name, A, B, loud=True):
    C_ref = A @ B
    result = run_array(A, B)
    if (np.array_equal(C_ref, result)):
        if (loud):
            print(name, " Pass")
        return True
    else:
        if (loud):
            print(name, " Fail")
            print("Array C_ref:")
            print(C_ref)
            print("Array acc:")
            print(result)
        return False

A = np.array([[1,2], [3,4]])
B = np.array([[5,6], [7,8]])
check("Stepper example", A, B)

# All zeros
A = np.zeros((N,N), dtype=int)
B = np.zeros((N,N), dtype=int)
check("Zero example", A, B)

# All max positive
A = np.full((N,N), 7)
B = np.full((N,N), 7)
check("Max + example", A, B)

# All max negative
A = np.full((N,N), -8)
B = np.full((N,N), -8)
check("Max - example", A, B)

# Most negative result
A = np.full((N,N), -8)
B = np.full((N,N), 7)
check("Max +/- example", A, B)

# All negative random
A = np.random.randint(-2**(DATA_W-1), 0, size=(N, N))
B = np.random.randint(-2**(DATA_W-1), 0, size=(N, N))
check("Random - example", A, B)

# Identity
A = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
B = np.eye(N, N, dtype=int)
check("ID matrix example", A, B)

# Random
for i in range(NUM_TESTS):
    A = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
    B = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
    passes = passes + check("1,000 random example", A, B, False)
if (passes == NUM_TESTS):
    print("1,000 random example. Pass: ",NUM_TESTS,"/",NUM_TESTS)
else:
    print("1,000 random example. Fail: ",NUM_TESTS,"/",NUM_TESTS)

# Back-to-back --- needs register, test in cocotb, checks the clear signal
#A = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
#B = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
#A = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
#B = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
#check("Back-to-back example", A, B)

# Rerun with N=3

# Rerun wiht N=4
