import os

import pandas as pd
import streamlit as st

import core
import upload

st.set_page_config(page_title="Ask-SQL", layout="wide")

try:
    if "GEMINI_API_KEY" in st.secrets and "GEMINI_API_KEY" not in os.environ:
        os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]
except Exception:
    pass

@st.cache_data
def load_examples():
    return core.load_dev()


SPIDER = "Spider sample databases"
UPLOAD = "Upload my own CSV / Excel"


def ask_sql_page() -> None:
    st.title("Ask-SQL")
    st.caption("Read-only execution, a timeout, a row limit, and schema linking. "
               "Generated SQL is shown before its results.")

    examples = load_examples()
    db_ids = sorted({ex["db_id"] for ex in examples})

    source = st.radio("Data source", [SPIDER, UPLOAD], index=0 if examples else 1,
                      horizontal=True)

    if source == SPIDER and not examples:
        st.info("The Spider sample databases are not available in the web version. "
                "To use this feature, clone the repository from GitHub and run it on your computer: "
                "https://github.com/YOUR-USERNAME/ask-sql")
        return

    if source == SPIDER:
        db_id = st.selectbox("Database", db_ids)
        example_questions = [e["question"] for e in examples if e["db_id"] == db_id][:5]
    else:
        uploaded = st.file_uploader("CSV or Excel file (.csv or .xlsx, up to 20 MB)",
                                    type=["csv", "xlsx"])
        if uploaded is None:
            st.info("Upload a file to start asking questions about it.")
            return
        try:
            info = upload.build_db(uploaded.name, uploaded.getvalue())
        except ValueError as e:
            st.error(str(e))
            return
        db_id = info["db_id"]
        example_questions = []

        with st.expander("Your data: preview and column names"):
            st.caption("The SQL name is what the generated query uses. "
                       "The original name is what your file called it.")
            for table, columns in info["column_names"].items():
                st.markdown(f"**Table `{table}`**")
                st.dataframe(pd.DataFrame(
                    [{"SQL name": sql, "Original name": orig} for sql, orig in columns.items()]),
                    hide_index=True)
                preview = core.run_query(db_id, f"SELECT * FROM {table} LIMIT 20")
                if preview["ok"]:
                    st.dataframe(pd.DataFrame(preview["rows"], columns=preview["columns"]),
                                 hide_index=True)

    use_linking = st.toggle("Use schema linking", value=True)

    with st.expander("Schema"):
        st.code(core.schema_to_text(core.get_schema(db_id)), language="text")

    if example_questions:
        with st.expander("Example questions for this database"):
            for q in example_questions:
                st.write("- " + q)

    question = st.text_input("Your question", max_chars=300)

    if st.button("Run", disabled=not question.strip()):
        with st.spinner("Generating SQL..."):
            try:
                out = core.answer(db_id, question.strip(), use_linking)
            except Exception as e:
                st.error(f"Generation failed: {e}")
                return

        st.subheader("Generated SQL")
        st.code(out["sql"] or "(empty)", language="sql")
        st.caption("Tables used: " + (", ".join(out["tables_used"]) or "none"))

        res = out["result"]
        if res["ok"]:
            st.subheader("Result")
            st.dataframe(pd.DataFrame(res["rows"], columns=res["columns"]))
            if res["truncated"]:
                st.warning(f"Showing the first {core.MAX_ROWS} rows.")
        else:
            st.error(f"Query was rejected or failed: {res['error']}")


ask_sql_page()