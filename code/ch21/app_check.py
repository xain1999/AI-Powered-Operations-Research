"""Chapter 21: run the dashboard headless with AppTest, change the
options as a user would, and print what the page shows."""
from streamlit.testing.v1 import AppTest

at = AppTest.from_file("../app/procure_app.py", default_timeout=300)
at.run()


def show(step: str) -> None:
    cost, check, short = at.metric[0], at.metric[1], at.metric[2]
    delta = cost.delta.split()[0]
    print(f"{step}: {cost.value} USD ({delta}), checker "
          f"{check.value}, stock-out {short.value}")


show("opened")
at.sidebar.slider[0].set_value(60).run()
show("S3 at most 60%")
at.sidebar.slider[0].set_value(100).run()
at.sidebar.checkbox[0].check().run()
show("protected")
at.sidebar.checkbox[0].uncheck().run()
at.sidebar.number_input[0].set_value(44.0).run()
show("44 m3")
at.button[0].click().run()
print("report:", at.markdown[-1].value.splitlines()[0])
print("exceptions:", len(at.exception))
