import duckdb, pandas as pd, numpy as np, json
from scipy import stats
con=duckdb.connect(); con.execute(open('sql/01_clean.sql').read())
o=con.execute("SELECT * FROM orders").df(); nc=con.execute("SELECT * FROM night_cost").df()
cust=pd.read_csv('data/customers.csv'); e=pd.read_csv('data/experiment_assignment.csv')
P=o[o.since_launch].copy(); P['hour']=P.ist.dt.hour
P['band']=pd.cut(P.hour,[-1,1,3,5,11,16,21,23],labels=['00-02','02-04','04-06','06-12','12-17','17-22','22-24'])
store=nc.groupby('city').cost.sum(); nk=P[P.night].groupby('city').size()
P['store_cost']=np.where(P.night,P.city.map(store/nk),0)
P['cm']=P.net_revenue-P.rider_cost-7-P.store_cost
R={}
def econ(by): 
    g=P.groupby(by,observed=True)
    return g[['gmv','net_revenue','rider_cost','store_cost','cm','refund']].mean().assign(packaging=7,orders=g.size(),cm_after_refund=lambda t:t.cm-t.refund).round(2).reset_index()
R['band']=econ('band'); R['city_night']=econ(['city','night'])
n=P[P.night]
R['night_total_cm']=n.cm.sum(); R['night_cm_refund']=(n.cm-n.refund).mean(); R['night_cm_ex_store']=(n.cm+n.store_cost).mean()
R['orders_per_store_night']=len(n)/(16*56); R['breakeven_orders']=2300/R['night_cm_ex_store']
R['empty_store_nights']=16*56-len(n.assign(d=n.ist.dt.date)[['store_id','d']].drop_duplicates())
# experiment: one row per assigned user
u=e.merge(cust,on='customer_id').set_index('customer_id'); T=u.experiment_group=='free_delivery'
def agg(f,col=None):
    g=f.groupby('customer_id'); return (g.size() if col is None else g[col].sum()).reindex(u.index,fill_value=0)
pre=o[~o.since_launch]
P['vm']=P.net_revenue-P.rider_cost-7; n=P[P.night]
u['pre_orders']=agg(pre); u['pre_gmv']=agg(pre,'gmv')
u['conv']=(agg(n)>0).astype(int); u['freq']=agg(n); u['gmv']=agg(n,'gmv'); u['nvm']=agg(n,'vm'); u['ncm']=agg(n,'cm')
u['day']=agg(P[~P.night]); u['totcm']=agg(P,'cm'); u['totcm_ref']=u.totcm-agg(P,'refund')
def row(name,a,b,va,vb,ma,mb):
    d=mb-ma; se=np.sqrt(va+vb); return dict(metric=name,control=ma,free=mb,diff=d,lo=d-1.96*se,hi=d+1.96*se,lift=100*d/abs(ma),p=2*stats.norm.sf(abs(d/se)))
def mean(name,col):
    a,b=u[~T][col],u[T][col]; return row(name,a,b,a.var()/len(a),b.var()/len(b),a.mean(),b.mean())
def ratio(name,num,den):
    s=[]
    for m in (~T,T):
        y,x=u[m][num],u[m][den]; r=y.sum()/x.sum(); s.append((r,(y-r*x).var()/x.mean()**2/len(x)))
    return row(name,None,None,s[0][1],s[1][1],s[0][0],s[1][0])
R['balance']=pd.DataFrame([mean('Pre-launch orders/user','pre_orders'),mean('Pre-launch GMV/user','pre_gmv')])
R['srm_p']=stats.chisquare([(~T).sum(),T.sum()]).pvalue; R['city_p']=stats.chi2_contingency(pd.crosstab(u.city,T))[1]
R['signup_p']=stats.ttest_ind(pd.to_datetime(u[T].signup_date).astype('int64'),pd.to_datetime(u[~T].signup_date).astype('int64')).pvalue
R['n']=((~T).sum(),T.sum())
R['exp']=pd.DataFrame([mean('Night conversion (share of users)','conv'),mean('Night orders/user','freq'),ratio('Night orders/night buyer','freq','conv'),
 ratio('Night AOV (INR)','gmv','freq'),ratio('Night margin/order, variable (INR)','nvm','freq'),ratio('Night margin/order, with store (INR)','ncm','freq'),
 mean('Night margin/user, variable (INR)','nvm'),mean('Night margin/user, with store (INR)','ncm'),mean('Day orders/user','day'),
 mean('All-hours margin/user (INR)','totcm'),mean('All-hours margin/user after refunds','totcm_ref')])
n=n.assign(week=(n.ist-pd.Timestamp('2026-09-28')).dt.days//7+1)
W=n.groupby(['customer_id','week']).size().unstack(fill_value=0).reindex(u.index,fill_value=0)
wk=[]
for w in range(1,9):
    u['w']=W[w]; wk.append(dict(mean('w','w'),week=w))
R['weekly']=pd.DataFrame(wk)
u['slope']=(W.values*(np.arange(1,9)-4.5)).sum(1)/42; R['slope']=mean('Weekly slope of night orders/user','slope')
# bonus 1: do night users order more by day?  difference-in-differences, per user per 8 weeks
u['nightuser']=u.conv==1
R['dayuse']=u.groupby('nightuser')[['pre_orders','day']].mean().reset_index()
# bonus 2: 4-week forecast = day-of-week mean of last 4 weeks, by city
D=n.groupby([n.ist.dt.normalize(),'city']).size().unstack()
def fc(train,dates): 
    m=train.iloc[-28:].groupby(train.iloc[-28:].index.dayofweek).mean(); return m.loc[dates.dayofweek].set_axis(dates)
bt=fc(D.iloc[:-14],D.index[-14:]); R['backtest_mape']=float((abs(bt.sum(1)-D.iloc[-14:].sum(1))/D.iloc[-14:].sum(1)).mean()*100)
F=fc(D,pd.date_range('2026-11-23',periods=28)); R['forecast']=F.groupby(np.arange(28)//7).sum().round().astype(int)
F.round(1).to_csv('outputs/night_forecast.csv',index_label='date')
