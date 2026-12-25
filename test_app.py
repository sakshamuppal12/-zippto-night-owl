from streamlit.testing.v1 import AppTest
app=AppTest.from_file("app.py",default_timeout=45).run()
def check(*values):
    assert not app.exception
    html=" ".join(e.value for e in app.markdown)
    assert all(v in html for v in values),values
check("29,343","−₹21.52","85.72%")
app.selectbox[1].select("All").run()
check("173,726")
app.selectbox[1].select("Night")
app.selectbox[0].select("Hyderabad").run()
check("−₹52.14")
app.selectbox[2].select(8)
app.selectbox[3].select("control")
app.radio[0].set_value("hour")
app.radio[1].set_value("Difference with 95% intervals")
app.text_input[0].set_value("repeat by week").run()
check("287","−₹45.07")
app.text_input[0].set_value("night margin in Hyderabad").run()
assert app.metric[-1].value=="−₹45.07"
app.button[0].click().run()
check("29,343")
app.slider[0].set_value(50)
app.slider[1].set_value(25.0)
app.selectbox[-1].select(11).run()
assert not app.exception and "LEFT JOIN" in app.code[0].value
print(app.metric[0].value)
