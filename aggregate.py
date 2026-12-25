from itertools import combinations
import pandas as pd

def export(frame,out):
    dims=['city','week','arm','band','hour']
    cols=['orders','gmv','net','discount','delivery_fee','revenue','rider','pack','fixed','cm','ontime']
    cells=frame.groupby(dims)[cols].sum().reset_index()
    assert cells.orders.min()>=5
    cells.round(6).to_csv(out/'totals.csv',index=False)
    # Each hour implies one band. Compute exact repeat rates before dropping buyer keys.
    tables=[]
    for length in range(4):
        for subset in combinations(dims[:3],length):
            for temporal in [[],['band'],['hour']]:
                group=list(subset)+temporal
                per=frame.groupby(group+['buyer']).orders.sum().ge(2)
                if group:
                    rates=per.groupby(level=group).mean().rename('repeat').reset_index()
                else:
                    rates=pd.DataFrame({'repeat':[per.mean()]})
                if 'hour' in group:
                    rates['band']=rates.hour.lt(4).map({True:'Night',False:'Day'})
                for dim in dims:
                    if dim not in rates:
                        rates[dim]='All'
                tables.append(rates[dims+['repeat']])
    pd.concat(tables).to_csv(out/'rates.csv',index=False,float_format='%.10f')
