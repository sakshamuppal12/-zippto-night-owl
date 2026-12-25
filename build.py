"""Run from the repo with the official v1.1 files unzipped into raw/."""
from pathlib import Path
import json, sqlite3
import pandas as pd
import numpy as np
from scipy import stats
out=Path('data')
out.mkdir(exist_ok=True)
def read(name):
    return pd.read_csv(f'raw/{name}.csv')
cost=json.load(open('raw/cost_sheet.json'))
stores=read('stores').set_index('store_id')
a=read('orders')
utc=a.created_at.str.endswith('Z')
assert utc.equals(a.source_system.eq('legacy_pos'))
a['ts']=pd.to_datetime(a.created_at.str[:19].str.replace('T',' '))+pd.to_timedelta(utc.astype(int)*330,unit='m')
a['canonical']=a.store_id.map(stores.city)
assert a.groupby('city').canonical.nunique().eq(1).all()
print(a.groupby(['city','canonical']).size(),(a.city!=a.canonical).sum())
print('exact',a.duplicated().sum(),'UTC band changes',((a.created_at.str[11:13].astype(int)<4)!=(a.ts.dt.hour<4)).sum())
a['city']=a.pop('canonical')
dup=a.duplicated('order_id')
assert len(a.drop(columns=['source_system','created_at']).drop_duplicates())==sum(~dup)
b=a[~dup]
print(b.groupby(['status','is_test']).size())
b=b[~b.is_test]
r=b[b.status=='REFUNDED'].copy()
r['parent']=r.order_id.str.removesuffix('-R')
d=b[b.status=='DELIVERED'].copy()
print('unlinked',(~r.parent.isin(d.order_id)).sum(),r.ts.max(),d.ts.max())
assert r.gmv.lt(0).all() and d.order_id.is_unique
d['refund']=-d.order_id.map(r.groupby('parent').gmv.sum()).fillna(0)
assert np.isclose(d.refund.sum(),-r.gmv.sum())
assert d.refund.between(0,d.gmv).all()
users=read('experiment_assignment').merge(read('customers'),validate='1:1',on='customer_id').set_index('customer_id')
assert len(users)==42000 and d.customer_id.isin(users.index).all()
users['arm']=users.experiment_group
d['arm']=d.customer_id.map(users.arm)
launch=pd.Timestamp('2026-09-28')
d['date']=d.ts.dt.normalize()
d['week']=(d.date-launch).dt.days//7+1
d['hour']=d.ts.dt.hour
d['band']=np.where(d.hour<4,'Night','Day')
d['ontime']=(d.delivered_minutes<=d.promised_minutes).astype(int)
assert d.delivered_minutes.notna().all()
d['net']=d.gmv-d.refund
d['revenue']=cost['gross_margin_on_goods']*(d.gmv-d.discount)+d.delivery_fee
d['rider']=d.hour.map(read('cost_rider_by_hour').set_index('hour').rider_cost_per_order)
d['pack']=cost['packaging_cost_per_order']
d['variable']=d.revenue-d.rider-d.pack
d['fixed']=0.
x=d[d.week>0].copy()
n=x[x.band=='Night']
print(d.groupby(['week','band']).size().unstack(),n.groupby(['arm','delivery_fee']).size())
enabled=stores[stores.night_enabled]
grid=pd.MultiIndex.from_product([enabled.index,pd.date_range(launch,x.date.max())],names=['store_id','date'])
counts=n.groupby(['store_id','date']).size().reindex(grid,fill_value=0)
assert counts.sum()==len(n)
print('empty',sum(counts==0),'grid',len(grid))
fee=cost['night_store_cost_per_store_per_night_inr']
# Allocate occupied shifts locally. Pool idle shifts over the same city and week.
idle=counts[counts==0].reset_index()
idle['city']=idle.store_id.map(stores.city)
idle['week']=(idle.date-launch).dt.days//7+1
pool=idle.groupby(['city','week']).size()*fee
sizes=n.groupby(['city','week']).order_id.transform('size')
x.loc[n.index,'fixed']=fee/n.groupby(['store_id','date']).order_id.transform('size')+pool.reindex(pd.MultiIndex.from_frame(n[['city','week']]),fill_value=0).to_numpy()/sizes
assert np.isclose(x.fixed.sum(),fee*len(grid))
x['cm']=x.variable-x.fixed
n=x[x.band=="Night"]
print(x.groupby(['city','band'])[['gmv','refund','discount','delivery_fee','revenue','rider','pack','fixed','cm']].mean().round(2).to_string())
print(x.groupby('band')[['variable','fixed','cm']].sum())
db=sqlite3.connect(':memory:')
for name,frame in [('raw',a[['order_id','created_at']]),('clean',d[['order_id']]),('post',x),('users',users.reset_index())]:
    frame.to_sql(name,db,index=False,chunksize=5000)
answers=[]
for query in Path('answers.sql').read_text().splitlines():
    ans=pd.read_sql_query(query,db)
    answers.append(dict(answer=' | '.join(', '.join(map(str,row)) for row in ans.values.tolist()),query=query))
pd.DataFrame(answers).to_csv(out/'answers.csv',index=False)
print(pd.DataFrame(answers).answer.to_list())
# User-level sums retain assigned non-buyers. Ratio inference uses user influence scores.
def by_user(frame,col='order_id'):
    g=frame.groupby('customer_id')
    v=g.size() if col=='order_id' else g[col].sum()
    return v.reindex(users.index,fill_value=0)
k=by_user(n)
tests=[]
def compare(label,y,den=None):
    values=[]
    variances=[]
    for arm in ['control','free_delivery']:
        mask=users.arm.eq(arm)
        z=y[mask].astype(float)
        w=den[mask] if den is not None else pd.Series(1.,index=z.index)
        est=z.sum()/w.sum()
        influence=(z-est*w)/w.mean()
        values.append(est)
        variances.append(influence.var()/len(z))
    diff=values[1]-values[0]
    se=np.sqrt(sum(variances))
    tests.append([label,*values,diff,diff-1.96*se,diff+1.96*se,2*stats.norm.sf(abs(diff/se))])
    return values,variances
pre=by_user(d[d.week<=0])
compare('Pre orders / user',pre)
compare('Conversion (pp)',100*(k>0))
v,s=compare('Orders / user',k)
lift=v[1]/v[0]
print('lift CI',np.exp(np.log(lift)+np.array([-1,1])*1.96*np.sqrt(sum(np.array(s)/np.square(v))))-1)
compare('Orders / buyer',k,(k>0).astype(int))
compare('AOV',by_user(n,'gmv'),k)
compare('CM / order',by_user(n,'cm'),k)
compare('CM / user',by_user(n,'cm'))
compare('Variable / user',by_user(n,'variable'))
day=by_user(x[x.band=='Day'])
compare('Day orders / user',day)
compare('All variable / user',by_user(x,'variable'))
early=by_user(n[n.week<=2])
late=by_user(n[n.week>=7])
compare('Late minus early / wk',(late-early)/2)
for i in range(1,9):
    compare(f'Week {i}',by_user(n[n.week==i]))
results=pd.DataFrame(tests,columns=['Metric','Control','Free','Delta','Low','High','p'])
results.to_csv(out/'tests.csv',index=False)
print(results.round(6).to_string(index=False))
print('SRM, city',stats.chisquare(users.arm.value_counts()).pvalue,stats.chi2_contingency(pd.crosstab(users.arm,users.city)).pvalue)
print(pd.DataFrame({'pre':pre,'day':day}).groupby(k>0).agg(['size','mean']))
print(n.groupby('customer_id').size().ge(2).value_counts())
print(x.groupby('band')[['gmv','discount','refund','delivery_fee','revenue','rider','pack','variable','fixed','cm']].mean().to_string())
weekly=n.groupby('week').size()
for window in [1,3,4]:
    pred=weekly.shift().rolling(window).mean()
    print(window,(pred-weekly).abs().iloc[4:].mean(),weekly.tail(window).mean())
print('break-even',fee/n.variable.mean())
from aggregate import export
x['orders']=1
export(x.rename(columns={'customer_id':'buyer'}),out)
