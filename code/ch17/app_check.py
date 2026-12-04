"""Chapter 17: run the Streamlit app headless with AppTest, change
the inputs as a user would, and print what the page shows."""
from streamlit.testing.v1 import AppTest

at = AppTest.from_file("../app/plan_app.py", default_timeout=120)
at.run()


def show(step: str) -> None:
    m = at.metric[0]
    print(f"{step}: {m.label} = {m.value} ({m.delta}); "
          f"checker {at.metric[1].value}")


show("opened")
at.sidebar.multiselect[0].set_value([2, 3]).run()
show("shift in weeks 2 and 3")
at.sidebar.slider[0].set_value(90).run()
show("demand 90%")
at.sidebar.slider[0].set_value(100).run()
at.sidebar.number_input[0].set_value(1500).run()
show("shift cost 1,500")
at.button[0].click().run()
report = at.markdown[-1].value
print("report:", report.splitlines()[2][:60], "...")
print("exceptions:", len(at.exception))
