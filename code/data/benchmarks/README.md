# Benchmark instances (Chapter 19)

| File | Problem | Original source | Reference value |
| --- | --- | --- | --- |
| `E-n22-k4.txt` | CVRP, 21 customers | Christofides and Eilon (1969), as distributed in CVRPLIB | 375, proven optimal (TSPLIB rounding of distances) |
| `RC208.vrp` | VRPTW, 100 customers | Solomon (1987) | see `RC208.sol` |
| `RC208.sol` | a solution of RC208 | distributed with the file | 4 routes, distance 776.1 (unrounded distances) |

The files were copied unchanged from the test data of the PyVRP
repository (https://github.com/PyVRP/PyVRP, `tests/data`, MIT license),
commit recorded in `SOURCE.txt`. They are read as data only.
