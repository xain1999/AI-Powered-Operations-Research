"""Listing 8.4 -- a property-based test finds the flaw in an
AI-drafted tolerance test and shrinks it to a minimal example."""
from hypothesis import given, settings
from hypothesis import strategies as st


def violates_draft(lhs: float, rhs: float, tol: float = 1e-6) -> bool:
    """[AI exhibit - constructed] Relative tolerance, lhs <= rhs."""
    return lhs > rhs * (1 + tol)


def violates(lhs: float, rhs: float, tol: float = 1e-6) -> bool:
    """lhs <= rhs, allowing tol absolute or tol relative slack."""
    return lhs > rhs + tol * max(1.0, abs(rhs))


rhs_values = st.floats(-1e6, 1e6, allow_nan=False)
noise = st.floats(0.0, 1e-9)                 # far below any tolerance


def boundary_is_not_a_violation(check):
    @settings(derandomize=True, database=None)
    @given(rhs=rhs_values, eps=noise)
    def prop(rhs, eps):
        assert not check(rhs + eps, rhs)    # boundary plus noise
    return prop


for check in (violates_draft, violates):
    try:
        boundary_is_not_a_violation(check)()
        print(f"{check.__name__}: property holds")
    except AssertionError as err:
        print(f"{check.__name__}: property FAILS")
        for note in getattr(err, "__notes__", []):
            print("   ", " ".join(note.split()))

print("exact boundary, rhs = -100:",
      "draft", violates_draft(-100.0, -100.0),
      " fixed", violates(-100.0, -100.0))
