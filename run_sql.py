import duckdb,re,json
con=duckdb.connect(); con.execute(open('sql/01_clean.sql').read())
out=[]
for block in open('sql/02_questions.sql').read().split('\n\n'):
    title,q=block.split('\n',1); a=con.execute(q).fetchall()
    out.append({'q':title[3:],'answer':'; '.join(' '.join(map(str,r)) for r in a),'sql':q.strip()})
json.dump(out,open('outputs/answers.json','w'),indent=1)
open('outputs/answer_table.md','w').write('# Answer table\n\n'+''.join(f"## {o['q']}\n**Answer:** {o['answer']}\n```sql\n{o['sql']}\n```\n\n" for o in out))
con.execute("COPY orders TO 'data/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)")
con.execute("COPY night_cost TO 'data/night_cost.parquet' (FORMAT parquet)")
for o in out: print(o['q'],'=>',o['answer'])
print(con.execute("""SELECT (SELECT count(*) FROM raw),(SELECT count(*) FROM std)-(SELECT count(*) FROM (SELECT DISTINCT * FROM raw)),
(SELECT count(*) FROM dedup),(SELECT count(*) FROM dedup WHERE is_test),(SELECT count(*) FROM dedup WHERE status='CANCELLED' AND NOT is_test),
(SELECT count(*) FROM dedup WHERE status='REFUNDED' AND NOT is_test),(SELECT count(*) FROM raw WHERE city NOT IN ('Mumbai','Bengaluru','Gurugram','Hyderabad')),
(SELECT count(*) FROM raw WHERE delivered_minutes IS NULL),(SELECT count(*) FROM raw WHERE is_test),(SELECT max(ist) FROM orders),(SELECT sum(cost) FROM night_cost)""").fetchone())
