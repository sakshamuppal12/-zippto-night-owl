from streamlit.testing.v1 import AppTest
app=AppTest.from_file('app.py',default_timeout=45).run()
assert not app.exception
assert app.metric[0].value=='173,726',app.metric[0].value
app.selectbox[1].select('Night').run()
assert app.metric[0].value=='29,343'
assert app.metric[3].value=='-21.52'
app.selectbox[0].select('Hyderabad').run()
assert app.metric[3].value=='-52.14'
app.selectbox[2].select(8)
app.selectbox[3].select('control')
app.radio[0].set_value('hour')
app.text_input[0].set_value('repeat by week').run()
assert not app.exception
print([m.value for m in app.metric])
assert app.metric[0].value=='287'
app.text_input[0].set_value('night margin in Hyderabad').run()
assert app.metric[-1].value=='-45.07'
