"""Listing 2.1 -- how sampling temperature reshapes next-token
probabilities (equation 2.3). Writes temperature.dat for Figure 2.2.

Context: the model has written "x_B + 2 x_H <=" and must choose the
next token. Logits are illustrative, and the arithmetic is exact.
"""
import numpy as np

tokens = ["100", "80", "50", "120", "1000"]
logits = np.array([4.0, 2.6, 1.8, 1.2, 0.2])
temps = [0.3, 1.0, 2.0]


def softmax(z: np.ndarray, t: float) -> np.ndarray:
    s = z / t
    s = s - s.max()                  # for numerical stability
    p = np.exp(s)
    return p / p.sum()


probs = {t: softmax(logits, t) for t in temps}

with open("temperature.dat", "w") as fh:     # data for the figure
    fh.write("token " + " ".join(f"T{t}" for t in temps) + "\n")
    for i, tok in enumerate(tokens):
        row = " ".join(f"{probs[t][i]:.4f}" for t in temps)
        fh.write(f"{tok} {row}\n")

print("token " + "".join(f"{'T=' + str(t):>9}" for t in temps))
for i, tok in enumerate(tokens):
    print(f"{tok:>5} " + "".join(f"{probs[t][i]:9.3f}" for t in temps))
for t in temps:
    print(f"T={t}: P(next token is not '100') = {1 - probs[t][0]:.3f}")
