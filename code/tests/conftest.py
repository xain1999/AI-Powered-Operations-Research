"""Hypothesis profiles. 'dev' (default) draws fresh random examples
on every run; 'ci' is derandomized, so a CI failure can be replayed
exactly. Select with HYPOTHESIS_PROFILE=ci."""
import os

from hypothesis import settings

settings.register_profile("dev", deadline=None)
settings.register_profile("ci", deadline=None, derandomize=True,
                          database=None, print_blob=True)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "dev"))
