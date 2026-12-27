import json,contextlib,io
exec(open('analysis.py').read())
from reportlab.lib.pagesizes import A4
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
S=getSampleStyleSheet(); S['BodyText'].fontSize=9.5; S['BodyText'].leading=12.5
S['Code'].fontSize=7; S['Code'].leading=8.5; S['Code'].leftIndent=0
story=[]
H=lambda t,l=2: story.append(Paragraph(t,S[f'Heading{l}']))
def para(*ts): story.extend(Paragraph(t,S['BodyText']) for t in ts)
def tab(rows):
    c=S['BodyText'].clone('c',fontSize=8,leading=10)
    t=Table([[Paragraph(str(x),c) for x in r] for r in rows],repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8e8e8')),('VALIGN',(0,0),(-1,-1),'TOP')])); story.extend([t,Spacer(1,6)])
H("Memo to the CFO: night delivery (8 weeks to 22 November 2026)",1)
para("<b>Decision: stop the free-delivery waiver now. Do not expand nights. Keep them on a 4-week conditional run at Rs 25, with fewer night stores.</b> You are right that nights burn cash today. Growth is right that night buyers come back, but the data does not show that this adds any daytime business.")
H("Three pieces of evidence",3)
para("<b>1. Nights lose money.</b> Contribution is Rs -21.52 per night order against Rs +97.17 by day, a loss of Rs 6.3 lakh in 8 weeks. After refunds it is Rs -34.44. A store-night needs about 47 orders to cover its Rs 2,300; it gets 33.",
"<b>2. Free delivery buys orders at a loss, and its effect has faded.</b> Night orders per user rose 14.9% over 8 weeks, but the lift fell from 36.6% in week 1 to 0.0% in week 8. All-hours margin per user fell Rs 14.19 (95% CI Rs 7.96 to 20.41 lower).",
"<b>3. The habit stays at night.</b> 85.7% of night buyers order at night again. But after launch they placed 3.44 day orders each, the same as users who never ordered at night (3.44).")
H("What to do",3)
tab([["Night margin per order, Rs","Now","All pay Rs 25","Rs 25 and 2 stores, not 4*"],["Bengaluru","-1.8","11.5","37.1"],["Mumbai","-9.4","4.3","33.0"],["Gurugram","-50.7","-37.0","12.1"],["Hyderabad","-52.1","-39.0","11.9"]])
para("*Assumes every order is retained and nothing else changes. This is untested. Refunds of about Rs 12 to 13 per order are not deducted in this table.",
"Run 2 night stores per city for 4 weeks. Close nights in any city where margin <b>after refunds</b> is still below zero. Gurugram and Hyderabad would be about break-even even in the best case, so they are first in line to close.")
H("Risks",3)
para("Fewer stores mean longer trips, so on-time % and demand may fall. The Rs 25 scenario uses current volume. There is no city without night delivery to compare against, so the day-order finding is not causal proof. Eight weeks cannot show long-term retention. The margin excludes refunds unless stated, and any fixed costs not in the cost sheet.")
story.append(PageBreak())
H("M1. Data quality")
tab([["Issue","Rows affected","Fix"],
["Duplicate order rows (1,133 are exact copies; others differ only in city spelling or time zone)","3,702","Convert time and city, keep one row per order_id"],
["City spellings (Bombay, BLR, Gurgaon, lower case and so on)","102,359 raw rows","Trim, lower case, map to 4 cities; checked against store and customer city"],
["UTC timestamps (legacy_pos, ending in Z); app rows are IST","102,224 raw rows","Add 5 h 30 min"],
["Test orders (C_TEST_QA, T ids, GMV Re 1)","917 raw, 900 after dedup","Removed"],
["Refunds as negative rows, id ends in -R","10,128 raw, 10,005 after dedup","All 10,005 matched to their order; summed per order"],
["Cancelled orders","8,661 after dedup and test removal","Excluded"],
["Blank delivered_minutes","18,921 raw","Expected: exactly the cancelled and refund rows"]])
tab([["Step","Rows"],["Raw","340,249"],["After removing duplicates","336,547"],["Less test rows","335,647"],["Less cancelled","326,986"],["Less refund rows = clean delivered orders","316,981"]])
H("M2. Unit economics since launch (Rs per order)")
para("Margin = 22% of (GMV - discount) + delivery fee - rider cost by IST hour - 7 packaging - night store cost. Store cost is 16 stores x 56 nights x Rs 2,300 = Rs 20,60,800, spread over night orders by city. No store-night was empty. <b>Night orders are not margin-positive.</b> Before store cost they earn Rs 48.71.")
cols=['orders','gmv','net_revenue','rider_cost','packaging','store_cost','cm','cm_after_refund']
head=['Orders','GMV','Net rev.','Rider','Pack.','Store','Margin','After refunds']
tab([['Hour band']+head]+[[r['band']]+[r[c] for c in cols] for _,r in R['band'].iterrows()])
tab([['City, period']+head]+[[f"{r.city}, {'night' if r.night else 'day'}"]+[r[c] for c in cols] for _,r in R['city_night'].iterrows()])
H("M4. Experiment: free night delivery (Rs 0) against control (Rs 25)")
b=R['balance']
para(f"<b>Randomisation.</b> {R['n'][0]:,} control and {R['n'][1]:,} free (sample ratio p={R['srm_p']:.2f}). City mix p={R['city_p']:.2f}. Pre-launch orders per user p={b.p[0]:.2f}, GMV per user p={b.p[1]:.2f}. Signup date does differ (p={R['signup_p']:.3f}; free users signed up about 3 days later). Adjusting for signup date and pre-launch orders gives +0.097 night orders and Rs -13.85 all-hours margin per user, so the conclusions hold.")
fm=lambda x: f"{x:.3f}" if abs(x)<10 else f"{x:.1f}"
tab([['Metric, per assigned user unless stated','Control','Free','Difference (95% CI)','p']]+[[r.metric,fm(r.control),fm(r.free),f"{fm(r['diff'])} ({fm(r.lo)} to {fm(r.hi)})",'<0.001' if r.p<.001 else f"{r.p:.3f}"] for _,r in R['exp'].iterrows()])
para("Conversion means at least one night order in 8 weeks; it did not change significantly. The gain is in frequency among night buyers. That comparison and AOV condition on buying at night, so they are descriptive. Intervals use normal approximations (delta method for ratios) and are not corrected for multiple tests. Per-order margin with store cost allocates a fixed cost, so read the per-user rows with care.")
H("Novelty effect",3)
tab([['Week since launch','Control','Free','Lift % ','p']]+[[r.week,f"{r.control:.4f}",f"{r.free:.4f}",f"{r.lift:.1f}",'<0.001' if r.p<.001 else f"{r.p:.3f}"] for _,r in R['weekly'].iterrows()])
s=R['slope']; para(f"The gap shrinks by {abs(s['diff']):.4f} night orders per user each week (95% CI {abs(s['hi']):.4f} to {abs(s['lo']):.4f}). The 8-week average of 14.9% overstates what to expect from here.",
"<b>Could the result be wrong?</b> Users in different groups share stores and riders, so one group can affect the other. The fade could also be seasonal rather than novelty, although control stayed flat. Weeks 7 and 8 cannot rule out a small remaining lift (see their intervals).")
H("M5. Dashboard")
para("app.py is a Streamlit dashboard with filters for city, hour band, week and experiment group, and a drill-down from city to store to order. It spreads store cost by city and week, so filtered margins can differ slightly from this report.")
H("Bonus")
du=R['dayuse']; para(f"<b>Do night users order more by day?</b> No. Day orders per user before launch: night users {du.pre_orders[1]:.3f}, others {du.pre_orders[0]:.3f}. After launch: {du.day[1]:.3f} and {du.day[0]:.3f}. Difference-in-differences is -0.053 orders per user per 8 weeks. The groups chose themselves and no significance test was run on this figure.",
f"<b>4-week night forecast</b> (day-of-week average of the last 4 weeks). Holdout error on daily total over the last 2 weeks: {R['backtest_mape']:.1f}%. It assumes current fees and stores, and no holiday effects. Daily values are in outputs/night_forecast.csv.")
tab([['Week from']+list(R['forecast'].columns)]+[[d]+list(R['forecast'].iloc[i]) for i,d in enumerate(['23 Nov','30 Nov','7 Dec','14 Dec'])])
H("M7. AI judgment")
para("<b>Where AI helped:</b> an AI assistant (Claude) profiled the data and wrote the SQL, statistics, dashboard and this report.",
"<b>How it was checked:</b> row counts reconcile from raw to clean; order city matches store and customer city on all delivered orders; every de-duplicated refund matches an order from the same customer; duplicate pairs agree exactly after time conversion; margin and experiment rates agree between SQL and pandas (both use the same cleaned table, so this does not test the cleaning).",
"<b>Where it was wrong:</b> it first matched refunds to orders on order_id as written and got zero matches. Refund ids carry an -R suffix. A join built on that assumption would have reported a 0% refund rate.")
H("M3. The 12 questions, with queries")
para("The queries run on the tables built by sql/01_clean.sql.")
for a in json.load(open('outputs/answers.json')):
    story.append(KeepTogether([Paragraph(a['q'],S['Heading4']),Paragraph('<b>Answer:</b> '+a['answer'],S['BodyText']),Preformatted(a['sql'],S['Code'],maxLineLength=110)]))
SimpleDocTemplate('outputs/Zippto_Night_Owl_report.pdf',pagesize=A4,leftMargin=40,rightMargin=40,topMargin=36,bottomMargin=36).build(story)
