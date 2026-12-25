from pathlib import Path
import pandas as pd
import streamlit as st
st.set_page_config(page_title='Night Owl | Zippto',layout='wide')
folder=Path(__file__).parent/'data'
@st.cache_data
def load():
    totals=pd.read_csv(folder/'totals.csv')
    rates=pd.read_csv(folder/'rates.csv',dtype=str).set_index(['city','week','arm','band','hour'])
    return totals,rates['repeat'].astype(float).to_dict()
base,rates=load()
st.sidebar.title('Explore orders')
df=base
for label,key in [('City','city'),('Hour band','band'),('Launch week','week'),('Experiment group','arm')]:
    value=st.sidebar.selectbox(label,['All']+sorted(base[key].unique().tolist()))
    if value!='All':
        df=df[df[key]==value]
st.sidebar.caption('Week 1 starts 28 Sep. Night covers midnight to 03:59 IST. Repeat counts buyers with 2+ deliveries inside the selection.')
st.caption('ZIPPTO   /   OPERATIONS                                      28 SEP – 22 NOV 2026')
st.title('Night Owl')
st.write('Do late deliveries pay for themselves?')
def metrics(t):
    count=t.orders.sum()
    key=tuple(str(t[col].iloc[0]) if t[col].nunique()==1 else 'All'
              for col in ['city','week','arm','band','hour'])
    return {'Orders':count,'GMV (₹)':t.gmv.sum(),'AOV (₹)':t.gmv.sum()/count,
            'CM / order (₹)':t.cm.sum()/count,'Repeat %':100*rates[key],
            'On time %':100*t.ontime.sum()/count}
m=metrics(df)
for column,(label,v) in zip(st.columns(3)+st.columns(3),m.items()):
    column.metric(label,f'{v:,.0f}' if label=='Orders' else f'{v:,.2f}')
st.divider()
def summary(key,frame=df):
    return pd.DataFrame([dict([(key,k)],**metrics(g)) for k,g in frame.groupby(key)]).set_index(key)
left,right=st.columns(2)
left.subheader('Margin per delivery · ₹')
left.bar_chart(summary('city')['CM / order (₹)'],color='#087F78')
right.subheader('Weekly deliveries')
right.bar_chart(summary('week')['Orders'],color='#5659B4')
st.subheader('Drill down')
key=st.radio('Break down by',['city','hour','band','week','arm'],horizontal=True)
table=summary(key)
st.dataframe(table.round(2),use_container_width=True)
st.download_button('Download breakdown',table.to_csv(),'breakdown.csv')
st.caption('Store costs are allocated before filtering. Hour uses the 24-hour IST clock.')
with st.expander('How the margin adds up · ₹ per order'):
    st.dataframe((df[['gmv','discount','delivery_fee','revenue','rider','pack','fixed','cm']].sum()/m['Orders']).round(2))
    st.write('Revenue = 22% × (GMV − discount) + fee. CM = revenue − rider − packaging − store allocation.')
st.subheader('Ask the data')
st.caption('Rule-based lookup. Use the sidebar to set scope. Try “Which city has the lowest margin?” or “Show repeat by week”.')
q=st.text_input('Question').lower()
# Apply named filters inside the sidebar selection.
scope=df
for field in ['city','band','arm']:
    words=q.replace('_',' ').replace('daytime','day')
    terms=[v for v in base[field].unique() if v.lower().replace('_',' ') in words]
    if terms and not any(word in q for word in [' versus ',' vs ',' and ']):
        scope=scope[scope[field].isin(terms)]
import re
match=re.search(r'week +([0-9]+)',q)
if match:
    scope=scope[scope.week==int(match.group(1))]
if q:
    st.caption(f'Using {scope.orders.sum():,} deliveries within the sidebar filters. Ask for one metric at a time.')
    metric=next((v for k,v in zip(['margin','repeat','on time','aov','gmv','order'],['CM / order (₹)','Repeat %','On time %','AOV (₹)','GMV (₹)','Orders']) if k in q.replace('-',' ')),None)
    axis=next((k for k in ['city','week','hour','arm','band'] if k in q),None)
    if scope.empty:
        st.info('No deliveries match that selection.')
    elif not metric:
        st.info('Include margin, repeat, on time, AOV, GMV or orders.')
    elif axis:
        st.table(summary(axis,scope)[[metric]].sort_values(metric,ascending=any(w in q for w in ['lowest','worst','least'])).round(2))
    else:
        st.metric(metric,f'{metrics(scope)[metric]:,.2f}')
with st.expander('Full study · independent of sidebar filters'):
    st.write('Free minus control, 95% intervals. Currency in INR. Weekly rows measure night orders per assigned user.')
    st.dataframe(pd.read_csv(folder/'tests.csv'),hide_index=True)
    for i,row in pd.read_csv(folder/'answers.csv').iterrows():
        st.write(f"Q{i+1} · {row.answer}")
        st.code(row.query,language='sql',wrap_lines=True)
