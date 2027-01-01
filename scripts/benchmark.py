import timeit

import draevik_native

N = 1000
best = min(timeit.repeat(draevik_native.memory, number=N, repeat=5))
print(f"memory(): {best / N * 1e6:.1f} microseconds per call")
