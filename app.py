"""Zippto Night Owl. Only precomputed group totals leave the analysis pipeline."""
import math
import re
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Night Owl · Zippto", page_icon="🌙", layout="wide")
ROOT = Path(__file__).parent
DATA = ROOT / "data"
GREEN, RED, BLUE = "#08786e", "#c54732", "#4767bd"
DIMS = ["city", "week", "arm", "band", "hour"]
LABELS = ["Orders", "GMV", "Average order", "Margin / order", "Repeat buyers", "On time"]


@st.cache_data
def load():
    orders = pd.read_csv(DATA / "totals.csv")
    repeats = pd.read_csv(DATA / "rates.csv", dtype=str).set_index(DIMS)
    return orders, repeats["repeat"].astype(float).to_dict()


base, rates = load()


def metrics(rows):
    # A repeat buyer can span weeks. Look up the entire slice instead of averaging rates.
    key = tuple(str(rows[c].iloc[0]) if rows[c].nunique() == 1 else "All" for c in DIMS)
    n = rows.orders.sum()
    return dict(zip(LABELS, [n, rows.gmv.sum(), rows.gmv.sum()/n,
                             rows.cm.sum()/n, 100*rates[key], 100*rows.ontime.sum()/n]))


def breakdown(rows, dim):
    return pd.DataFrame([{dim: k, **metrics(group)} for k, group in rows.groupby(dim)])


def money(v):
    return ("−" if v < 0 else "") + f"₹{abs(v):,.2f}"


def display_value(name, v):
    if name == "Orders":
        return f"{v:,.0f}"
    if name in LABELS[4:]:
        return f"{v:.2f}%"
    return money(v)


def plot(chart, height=230):
    chart = (chart.properties(height=height,background="transparent").configure_view(stroke=None)
             .configure_axis(domain=False, tickSize=0, gridColor="#e5eaf0", labelPadding=8,
                             labelColor="#516075", labelFontSize=12, title=None))
    st.altair_chart(chart, use_container_width=True, theme=None)


st.markdown("""
<style>
.block-container{max-width:1330px;padding:3.6rem 3% 3rem}
[data-testid="stHeader"]{background:#f5f6f8}
[data-testid="stVerticalBlock"]{gap:.8rem}
[data-testid="stVerticalBlockBorderWrapper"]:not(:has(.hero)){border-radius:16px}
[data-baseweb="select"]>div{border:1px solid #dbe2eb}
[data-baseweb="tab-panel"] [data-testid="stVerticalBlockBorderWrapper"]{background:white}
[data-testid="stTabs"]{margin-top:6px}
.hero{position:relative;overflow:hidden;background:linear-gradient(115deg,#102139,#20396a);
color:white;border-radius:18px;padding:23px 28px;margin-bottom:14px}
.hero b{color:#94e2ce;letter-spacing:2px;font-size:12px}
.hero h1{color:white;font-size:32px;letter-spacing:-1px;padding:5px 0;line-height:1.2}
.hero p{margin:4px 0 0;color:#e2eaf8;font-size:15px;max-width:70%}
.hero svg{position:absolute;right:0;bottom:0;height:100%;max-width:29%}
.strip{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px}
.stat{background:white;border:1px solid #e2e7ee;padding:15px 14px;border-radius:13px}
.stat small{color:#52647a;font-size:13px}
.stat strong{display:block;font-size:clamp(18px,1.8vw,26px);letter-spacing:-.6px;margin-top:4px}
.stat em{font-style:normal;font-size:12px;color:#5b697e}
.loss{background:#fff0ea;border-color:#ffdace}.gain{background:#def5ee;border-color:#c0e9dc}
.loss strong{color:#b33620}.gain strong{color:#036c5c}
[data-baseweb="tab-list"]{gap:24px}
[data-baseweb="tab"] p{font-size:15px;font-weight:600}
@media(max-width:970px){.strip{grid-template-columns:repeat(3,1fr)}}
@media(max-width:650px){.strip{grid-template-columns:repeat(2,1fr)}.hero svg{display:none}
.hero p{max-width:100%}.hero h1{font-size:25px}.hero{padding:18px}.stat{padding:10px}}
</style>
""", unsafe_allow_html=True)

# Decorative night skyline. No external assets or tracking.
st.markdown("""
<div class="hero"><b>ZIPPTO &nbsp; / &nbsp; NIGHT OWL</b>
<h1>Do late deliveries pay for themselves?</h1>
<p>Over eight weeks, each night order lost ₹21.52. Day orders earned ₹97.17 each.</p>
<svg viewBox="0 0 320 150" preserveAspectRatio="xMaxYMax meet" aria-hidden="true">
<defs><pattern id="windows" width="17" height="14" patternUnits="userSpaceOnUse">
<rect x="3" y="3" width="6" height="5" fill="#80b6d6" opacity=".55"/></pattern></defs>
<path d="M227 15a31 31 0 1 0 37 38 32 32 0 0 1-37-38" fill="#ffdf94"/>
<path d="M55 33h10m-5-5v10m76 14h8m-4-4v8m148-31h8m-4-4v8" stroke="#98e7da" stroke-width="2"/>
<path d="M0 150v-30h28V94h38V62h32v42h48V77h30v47h50V96h50V65h44v85" fill="#36578c"/>
<path d="M0 150v-16h45v-25h39V80h30v41h61V90h30v22h50V79h41v42h24v29" fill="#112845"/>
<path d="M84 85h28v47H84zm93 12h25v33h-25zm80-13h35v48h-35z" fill="url(#windows)"/>
<path d="M0 137h320" stroke="#5ac7b2" stroke-width="2"/>
<path d="M90 101h6m83 14h6m90-14h6" stroke="#ffdc8c" stroke-width="5"/>
</svg></div>
""", unsafe_allow_html=True)

weeks = {i: (pd.Timestamp("2026-09-28")+pd.Timedelta(weeks=i-1)).strftime("%d %b") for i in range(1,9)}
names = {"free_delivery":"Free delivery","control":"Control","Night":"Night · 00–04","Day":"Day · 04–24"}
filters = [("City","city"),("Hour band · IST","band"),("Launch week","week"),("Experiment group","arm")]


def reset():
    for _, key in filters:
        st.session_state[key] = "Night" if key == "band" else "All"


if "band" not in st.session_state:
    reset()
df = base
controls = st.columns([1,1,1,1,.54], vertical_alignment="bottom")
for col, (label, key) in zip(controls,filters):
    options = ["All"] + sorted(base[key].unique().tolist())
    value = col.selectbox(label, options, key=key,
                          format_func=lambda v: f"W{v} · {weeks[v]}" if v in weeks else names.get(v,v))
    if value != "All":
        df = df[df[key] == value]
controls[-1].button("Reset",on_click=reset,use_container_width=True)
m = metrics(df)
notes = ["Delivered", "Before refunds", "Gross basket", "After store costs", "2+ orders", "Within promise"]
cards = []
for label, note in zip(LABELS,notes):
    number = display_value(label,m[label])
    if label == "GMV" and m[label] >= 100000:
        number = f"₹{m[label]/100000:,.2f} L"
    style = ("loss" if m[label] < 0 else "gain") if label == "Margin / order" else ""
    cards.append(f'<div class="stat {style}" title="{display_value(label,m[label])}"><small>{label}</small><strong>{number}</strong><em>{note}</em></div>')
st.markdown('<div class="strip">'+''.join(cards)+'</div>',unsafe_allow_html=True)
overview, economics, experiment, ask, audit = st.tabs(
    ["Order trends","Break-even","Fee experiment","Ask the data","Answers & SQL"])

with overview:
    left,right = st.columns(2)
    with left.container(border=True):
        st.markdown("#### Which cities cover their costs?")
        st.caption("Contribution per delivery in ₹ · selected orders")
        cities = breakdown(df,"city").sort_values("Margin / order",ascending=False)
        cities["value"] = cities["Margin / order"]
        cities["label"] = cities.value.map(money)
        extent = max(abs(cities.value).max(),1)
        scale = alt.Scale(domain=[min(0,cities.value.min())-.25*extent,max(0,cities.value.max())+.25*extent])
        chart = alt.Chart(cities).encode(y=alt.Y("city:N",sort=list(cities.city)),
                     x=alt.X("value:Q",scale=scale,axis=alt.Axis(tickCount=6)),tooltip=["city","Orders","label"])
        bars = chart.mark_bar(size=25,cornerRadius=4).encode(color=alt.condition(
            "datum.value < 0",alt.value(RED),alt.value(GREEN)))
        zero = alt.Chart(pd.DataFrame({"v":[0]})).mark_rule(color="#bac5ce").encode(x="v:Q")
        labels = [chart.transform_filter(cond).mark_text(align=align,dx=dx,fontSize=12,fontWeight="bold",
                  color="#20334b").encode(text="label:N") for cond,align,dx in
                  [("datum.value < 0","right",-6),("datum.value >= 0","left",6)]]
        plot(alt.layer(zero,bars,*labels),210)
        best = cities.iloc[0]
        if cities.value.max() < 0 and len(cities)>1:
            st.caption(f"All four cities lost money. {best.city} came closest to break-even at {money(best.value)} per order.")
        else:
            st.caption(f"{best.city} · {money(best.value)} per order across {best.Orders:,} deliveries.")
    with right.container(border=True):
        title,picker=st.columns([1,1],vertical_alignment="center")
        title.markdown("#### Order patterns")
        chosen=picker.selectbox("Chart metric",LABELS,label_visibility="collapsed")
        dim="week" if df.week.nunique()>1 else "hour"
        trend=breakdown(df,dim)
        trend["period"] = trend[dim].map(weeks) if dim=="week" else trend.hour.map(lambda h:f"{h:02}:00")
        trend["amount"]=trend[chosen]
        trend["formatted"]=trend.amount.map(lambda v:display_value(chosen,v))
        chart=alt.Chart(trend).mark_line(point=alt.OverlayMarkDef(filled=True,size=65),strokeWidth=3,color=GREEN).encode(
            x=alt.X("period:O",sort=list(trend.period),axis=alt.Axis(labelAngle=-35)),
            y=alt.Y("amount:Q",scale=alt.Scale(zero=False)),
            tooltip=[alt.Tooltip("period:N",title="Week of" if dim=="week" else "Hour"),alt.Tooltip("formatted:N",title=chosen)])
        st.caption("Week beginning · IST" if dim=="week" else "Hour of day · IST")
        plot(chart,210)
        peak=trend.loc[trend.amount.idxmax()]
        st.caption(f"Peak {'week' if dim=='week' else 'hour'} · {peak.period} · {peak.formatted} {chosen.lower()}.")
    st.markdown("#### Compare delivery results")
    key=st.radio("Break down by",["city","hour","week","arm","band"],horizontal=True,
                 format_func=lambda x:{"arm":"Experiment group","hour":"Hour (IST)"}.get(x,x.title()))
    table=breakdown(df,key)
    st.dataframe(table.round(2),hide_index=True,use_container_width=True)
    st.download_button("Download filtered CSV",table.to_csv(index=False),"night-owl.csv")
    st.caption("GMV and margins in rupees. Repeat and on-time rates in %. A buyer counts as repeat after two deliveries in the selected slice.")

with economics:
    a,b=st.columns(2)
    with a.container(border=True):
        st.markdown("#### Follow one average order")
        st.caption("Based on the four filters above")
        avg=df.select_dtypes("number").sum()/m["Orders"]
        rows=[("Basket value",avg.gmv),("Discount",-avg.discount),("22% of discounted basket",.22*(avg.gmv-avg.discount)),
              ("Delivery fee",avg.delivery_fee),("Net revenue",avg.revenue),("Rider",-avg.rider),
              ("Packaging",-avg.pack),("Store allocation",-avg.fixed),("Contribution",avg.cm)]
        for title,amount in rows:
            l,r=st.columns([3,1])
            l.write(title)
            r.write(money(amount))
        st.caption("Refunds reduce net GMV. The cost sheet bases revenue on gross GMV less discounts.")
    with b.container(border=True):
        st.markdown("#### Can a night shift break even?")
        night=base[base.band=="Night"]
        city=st.session_state.city
        if city!="All":
            night=night[night.city==city]
        st.caption(f"{city if city!='All' else 'All cities'} · all eight weeks and both groups. This scenario uses the city filter only.")
        shifts=night.fixed.sum()/2300
        volume=night.orders.sum()/shifts
        unit=(night.cm.sum()+night.fixed.sum()-night.delivery_fee.sum())/night.orders.sum()
        fee=night.delivery_fee.sum()/night.orders.sum()
        st.write(f"Observed average of **{volume:.1f} orders** per store-night with **{money(fee)}** collected per order.")
        volume_sim=st.slider("Orders per store-night",5,100,round(volume),key=f"qty-{city}")
        fee_sim=st.slider("Average fee collected (₹)",0.,35.,round(fee,2),.01,key=f"fee-{city}")
        profit=volume_sim*(unit+fee_sim)-2300
        needed=math.ceil(2300/(unit+fee_sim))
        st.metric("Simulated contribution per store-night",money(profit))
        if volume_sim < needed:
            st.write(f"**{needed-volume_sim} more deliveries** would cover the remaining {money(-profit)} loss.")
        else:
            st.write(f"The shift clears its fixed cost by **{money(profit)}**.")
        st.write(f"At this fee, **{needed} orders** cover a ₹2,300 shift.")
        st.caption("Basket mix, rider and packaging costs stay fixed. Try ₹0 and ₹25. Demand may change when the price changes.")

with experiment:
    st.caption("Full experiment · 42,000 assigned users including non-buyers · filters above do not apply")
    st.markdown("### Free delivery lifted orders by 14.86%. Did it pay?")
    st.write("The offer cost ₹12.48 per assigned user in night contribution before fixed store costs. The extra orders did not cover the fees given up.")
    tests=pd.read_csv(DATA/"tests.csv")
    weekly=tests[tests.Metric.str.startswith("Week ")].copy()
    weekly["Week"]=range(1,9)
    mode=st.radio("View",["Orders per assigned user","Difference with 95% intervals"],horizontal=True)
    if mode.startswith("Orders"):
        lines=weekly.melt(id_vars="Week",value_vars=["Control","Free"],var_name="Group",value_name="Orders")
        plot(alt.Chart(lines).mark_line(point=True,strokeWidth=3).encode(
            x=alt.X("Week:O",axis=alt.Axis(labelAngle=0)),y=alt.Y("Orders:Q",scale=alt.Scale(zero=False)),
            color=alt.Color("Group:N",scale=alt.Scale(range=[BLUE,GREEN]),legend=alt.Legend(orient="top")),
            tooltip=["Week","Group",alt.Tooltip("Orders:Q",format=".5f")]))
    else:
        points=alt.Chart(weekly).encode(x=alt.X("Week:O",axis=alt.Axis(labelAngle=0)),
                   tooltip=["Week","Delta","Low","High"])
        plot(points.mark_rule(color=BLUE).encode(y="Low:Q",y2="High:Q")+
             points.mark_circle(size=80,color=BLUE).encode(y="Delta:Q")+
             alt.Chart(pd.DataFrame({"zero":[0]})).mark_rule(strokeDash=[4,4]).encode(y="zero:Q"))
    st.write("By week 8 the groups were almost level. The average weekly gap shrank by 0.0222 orders per user from weeks 1–2 to weeks 7–8. That suggests novelty, but eight weeks cannot establish long-term retention.")
    st.caption("Free minus control · pointwise 95% intervals · conversion differences in percentage points. Weekly comparisons are exploratory.")
    results=tests.iloc[:11].copy()
    results["p"]=results.p.map(lambda v:"<0.001" if v<.001 else f"{v:.3f}")
    st.dataframe(results.round(4),hide_index=True,use_container_width=True)
    st.write("**Recommendation** · Pause the blanket waiver. Pilot paid nights in Bengaluru and measure all-day contribution and delivery times before changing store hours.")

with ask:
    st.markdown("#### Ask about the selected orders")
    st.caption("Keyword lookup · one metric at a time. Use the top filters for a specific place, week or group.")
    examples=["Which city has the lowest margin?","Show repeat by week","On time by hour"]
    for col,sample in zip(st.columns(3),examples):
        if col.button(sample,use_container_width=True):
            st.session_state.question=sample
    q=st.text_input("Question",key="question",placeholder="Try GMV by city").lower().replace("-"," ")
    if q:
        scope=df
        words=q.replace("_"," ").replace("daytime","day")
        for field in ["city","band","arm"]:
            matches=[v for v in base[field].unique() if re.search(r"\b"+v.lower().replace("_"," ")+r"\b",words)]
            if matches:
                scope=scope[scope[field].isin(matches)]
        match=re.search(r"week +(\d+)",q)
        if match:
            scope=scope[scope.week==int(match.group(1))]
        keywords={"margin":3,"profit":3,"repeat":4,"on time":5,"aov":2,"average order":2,"gmv":1,"orders":0}
        idx=next((i for word,i in keywords.items() if word in q),None)
        axis=next((k for k in ["city","week","hour","arm","band"] if k in q and not (k=="week" and match)),None)
        if "group" in q:
            axis="arm"
        if scope.empty:
            st.info("No deliveries match. Check the filters above.")
        elif idx is None or re.search(r"\b(refund|forecast|discount|cost|median)\b",q):
            st.info("Choose orders, margin per order, GMV, AOV, repeat or on-time rate.")
        else:
            label=LABELS[idx]
            if axis:
                ranked=breakdown(scope,axis).sort_values(label,ascending=any(w in q for w in ["lowest","worst","least"]))
                st.write(f"**{ranked.iloc[0][axis]}** · {display_value(label,ranked.iloc[0][label])} ({label.lower()})")
                st.table(ranked[[axis,label]].set_index(axis).round(2))
            else:
                st.metric(label,display_value(label,metrics(scope)[label]))

with audit:
    st.caption("Full study · fixed answers from SQLite, independent of the filters")
    questions=["How many delivered orders survived cleaning?","How do cities rank on net GMV?",
               "What share of deliveries came at night?","What was the average basket?",
               "How often did orders arrive on time?","How much did each order contribute?",
               "Which city lost the most per night order?","How many night buyers returned?",
               "What share of GMV was refunded?","How many duplicate rows were removed?",
               "How many raw timestamps were UTC?","How did free delivery affect night orders per user?"]
    units=["orders · 16 weeks","₹","%","₹","%","₹ per order","₹ per order","%","%","rows","rows","Free, control, percentage lift"]
    answers=pd.read_csv(DATA/"answers.csv")
    number=st.selectbox("Business question",range(12),format_func=lambda i:f"{i+1}. {questions[i]}")
    row=answers.iloc[number]
    st.markdown(f"#### {row.answer}")
    st.caption(units[number])
    st.code(row.query,language="sql",wrap_lines=True)
    st.write("SQL runs on the tables created by build.py. Night starts at midnight and ends before 04:00 IST. The launch window runs from 28 September through 22 November 2026.")
    st.download_button("Download all 12 answers and queries",answers.to_csv(index=False),"answers.csv")
    with st.expander("Cleaning checks and AI use"):
        st.write("340,249 raw rows → 336,547 unique records → 335,647 after tests → 326,986 after cancellations → 316,981 deliveries after linking 10,005 refunds. Of those, 173,726 were placed since launch.")
        st.write("AI assisted with code, design and analysis. An early AI-written test expected 173,725 post-launch deliveries. Adding 144,383 day and 29,343 night deliveries exposed the error. The corrected check is in test_app.py.")
st.divider()
st.caption("Saksham Uppal   ·   28 Sep – 22 Nov 2026   ·   [CFO memo and report](https://github.com/sakshamuppal12/-zippto-night-owl/blob/main/Night-Owl.pdf)   ·   [Source and tests](https://github.com/sakshamuppal12/-zippto-night-owl)")
