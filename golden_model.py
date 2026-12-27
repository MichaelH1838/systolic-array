# Golden model for matrix operations
import numpy as np
np.random.seed(1)
N = 2
DATA_W = 4

# Initialize matrices
A = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
B = np.random.randint(-2**(DATA_W-1), 2**(DATA_W-1), size=(N, N))
acc = np.zeros((N, N), dtype=int)

C_ref = A @ B

# Print matrices for verification
print("Matrix A:")
print(A)
print("Matrix B:")
print(B)
print("Matrix C (initialized to zeros):")
print(acc)
print("Reference Matrix C (A @ B):")
print(C_ref)
