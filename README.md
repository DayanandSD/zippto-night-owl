# Zippto Night Owl
- Report (CFO memo on page 1): outputs/Zippto_Night_Owl_report.pdf
- Answer table: outputs/answer_table.md
- SQL: sql/01_clean.sql, sql/02_questions.sql
- Live dashboard: https://zippto-night-owl-dayanand.streamlit.app

## Run
Put the dataset CSV/JSON files in data/, then:

    pip install -r requirements.txt
    python run_sql.py
    python report.py
    streamlit run app.py

## Deploy
Push to a new public GitHub repo, then on share.streamlit.io create an app from it with main file app.py.
