import pandas as pd, numpy as np, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
@st.cache_data
def load():
    o=pd.read_parquet('data/orders_clean.parquet'); c=pd.read_parquet('data/night_cost.parquet')
    start=pd.Timestamp('2026-08-03')
    o['week']=(o.ist-start).dt.days//7+1; c['week']=(pd.to_datetime(c.night_date)-start).dt.days//7+1
    o['hour_band']=pd.cut(o.ist.dt.hour,[-1,1,3,5,11,16,21,23],labels=['00-02','02-04','04-06','06-12','12-17','17-22','22-24']).astype(str)
    # night store cost spread over night orders of the same city and week
    per=c.groupby(['city','week']).cost.sum()/o[o.night].groupby(['city','week']).size()
    o['store_cost']=np.where(o.night, per.reindex(pd.MultiIndex.from_frame(o[['city','week']])).values, 0)
    o['margin']=o.net_revenue-o.rider_cost-7-o.store_cost
    o['on_time']=(o.delivered_minutes<=o.promised_minutes).astype(int)
    return o
o=load()
st.title("Zippto Night Owl: do nights pay?")
s=st.sidebar
def pick(label,col): return s.multiselect(label,sorted(o[col].unique()),placeholder="All")
filters={'city':pick("City",'city'),'hour_band':pick("Hour band (IST)",'hour_band'),'week':pick("Week (9 = night launch)",'week'),'grp':pick("Experiment group",'grp')}
refunds=s.checkbox("Deduct refunds from margin",False)
f=o
for col,v in filters.items():
    if v: f=f[f[col].isin(v)]
if f.empty: st.warning("No orders match these filters."); st.stop()
if refunds: f=f.assign(margin=f.margin-f.refund)
def kpis(d):
    k=d.groupby('customer_id').size()
    return {"Orders":len(d),"GMV (Rs)":d.gmv.sum(),"AOV (Rs)":d.gmv.mean(),"Margin/order (Rs)":d.margin.mean(),"Repeat rate %":100*(k>=2).mean(),"On-time %":100*d.on_time.mean()}
for col,(k,v) in zip(st.columns(6),kpis(f).items()): col.metric(k,f"{v:,.0f}" if k in("Orders","GMV (Rs)") else f"{v:,.1f}")
metric=st.selectbox("Trend metric",list(kpis(f)))
split=st.radio("Split by",['night','city','grp','hour_band'],horizontal=True)
st.line_chart(pd.DataFrame([{'week':w,split:str(g),metric:kpis(d)[metric]} for (w,g),d in f.groupby(['week',split])]),x='week',y=metric,color=split)
st.subheader("Drill down: city, then store, then orders")
def table(col): return pd.DataFrame([{col:g,**kpis(d)} for g,d in f.groupby(col)]).round(1)
st.dataframe(table('city'),hide_index=True)
city=st.selectbox("City",sorted(f.city.unique())); f=f[f.city==city]
st.dataframe(table('store_id'),hide_index=True)
store=st.selectbox("Store",sorted(f.store_id.unique()))
st.dataframe(f[f.store_id==store].sort_values('ist',ascending=False).head(500)[['order_id','ist','hour_band','grp','gmv','discount','delivery_fee','refund','margin','on_time']],hide_index=True)
st.caption("Cleaned, delivered orders. Margin = 22% of (GMV − discount) + delivery fee − rider − Rs 7 packaging − night store cost. Repeat rate = customers with 2+ orders within the current selection.")
