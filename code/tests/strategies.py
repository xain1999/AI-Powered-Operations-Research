"""Hypothesis strategies for Kestrelwood instances (Chapter 8)."""
from dataclasses import replace

from hypothesis import strategies as st

from aior.data.kestrelwood import plant_data

# The book's generator varies only the seed and the horizon ...
plants = st.builds(plant_data, seed=st.integers(0, 10**6),
                   n_weeks=st.integers(1, 6))


@st.composite
def plants_wide(draw):
    """... this one also varies overtime cost and warehouse space, so
    that overtime and space become binding in some instances. The
    space floor 3.5 m2 keeps the end-stock rule satisfiable (the
    starting stock needs 3.2 m2)."""
    D = draw(plants)
    k_scale = draw(st.floats(0.1, 1.5))
    return replace(D, k={r: k_scale * v for r, v in D.k.items()},
                   W=draw(st.floats(3.5, 15.0)))
