# Text-to-SQL and Sales Dashboard

Ask a question in plain English, get SQL back, and see the result. This project also has a small sales analysis and dashboard built on the Superstore dataset.

## The problem

A lot of useful data sits in databases. To get an answer from it, you usually need to know SQL, or you need to wait for someone who does. People who know what they want to ask often can't ask it themselves.

## What this project does

**Text-to-SQL.** You type a question like "How many singers are there?" or upload a CSV and ask about it. The app sends the table structure and your question to Gemini, gets a SQL query back, runs it, and shows you both the query and the result. The SQL is always shown first, so you can check it before trusting the answer.

A few things I cared about while building it:

- Queries run in read-only mode. Anything that writes or changes data, like `DELETE`, `DROP`, or `ATTACH`, is blocked.
- Queries have a time limit and a row limit, so one bad query can't hang the app or dump a huge table.
- For large schemas, a schema linking step picks only the tables that look relevant to the question, which keeps the prompt smaller.
- The file contents never go to Gemini. Only the table and column names and your question do.

**Sales analysis and dashboard.** A cleaning and analysis script answers a few business questions (margins by region and category, how discounts affect profit, which sub-categories lose money) and saves charts. A Streamlit dashboard lets you filter by region, category, and date.

**Evaluation.** A script measures how accurate the text-to-SQL system is on a fixed sample of Spider questions, with and without schema linking, and saves the results.

## Results

Measured on 200 Spider dev questions (fixed random sample, seed 42), using Gemini `gemini-3.5-flash-lite`:

| Setting | Execution accuracy | Exact match | Valid SQL rate |
|---|---|---|---|
| With schema linking | 80.0% | 23.5% | 98.5% |
| Without schema linking | 82.0% | 24.5% | 99.0% |

- With 160 of 200 correct, the 95% confidence interval is roughly 74% to 85%.
- Accuracy drops as queries get harder: 86% on easy, 82% on medium, and 71% on hard, for linking. Difficulty here is a simple rule, not Spider's official measure.
- Schema linking did not improve accuracy at this sample size. The 2-point gap (4 questions) is within noise.
- Execution accuracy counts a correct answer as correct even if its columns come in a different order. The first version of the scorer didn't, which reduced the score by about 2 to 3 points.
- Manual review of the 35 to 31 remaining wrong results found that about a third were errors in Spider's reference SQL rather than in the model's answer. Those are still counted as wrong.
- Blocked write or injection attempts in the safety tests: 10 of 10.

To reproduce: `python evaluate_metrics.py --n 200`. Your numbers may vary slightly depending on the model version and the sample.

## Screenshots

![Text-to-SQL app](docs/screenshots/app_spider.png)

![CSV upload](docs/screenshots/app_upload.png)

![Sales dashboard](docs/screenshots/dashboard.png)

## Project structure

```
app.py                  Text-to-SQL web app (Streamlit)
core.py                 Schema extraction, SQL safety, prompting, Gemini calls, evaluation
upload.py               Turns an uploaded CSV or Excel file into a SQLite database
evaluate_metrics.py     Runs the accuracy evaluation and saves results
dashboard.py            Sales dashboard (Streamlit)
analysis/eda.py         Sales cleaning, KPIs, and charts
prepare_data.py         Copies the Spider files into data/spider
notebook.ipynb          The original experiments
data/                   Spider sample data (see Setup)
docs/screenshots/       Screenshots used in this README
```

## Setup

You need Python 3.11 or newer and a Gemini API key from Google AI Studio.

```bash
git clone <your-repo-url>
cd text2sql
python -m venv .venv
```

Activate the environment:

- Windows (PowerShell): `.venv\Scripts\activate`
- Mac or Linux: `source .venv/bin/activate`

Install the dependencies:

```bash
pip install -r requirements.txt
```

### Data

The Spider dataset isn't included in this repo because of its license. Download it from the official Spider site, unzip it somewhere, and run:

    python prepare_data.py path/to/spider_data

For the sales dashboard, download a Superstore CSV that includes the columns Order ID, Order Date, Region, Category, Sub-Category, Sales, Profit, and Discount (the version with about 10,000 rows). Save it as `data/superstore.csv`. The app will tell you if any columns are missing.

### API key

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and add your key:

```toml
GEMINI_API_KEY = "your_key_here"
```

The evaluation script reads the key from an environment variable instead, so set it in your terminal before running it:

- Windows (PowerShell): `$env:GEMINI_API_KEY="your_key_here"`
- Mac or Linux: `export GEMINI_API_KEY="your_key_here"`

## Running it

Start the app:

    streamlit run app.py

Use the sidebar to switch between **Text-to-SQL** (Spider databases or your own CSV or Excel file) and **Sales dashboard**.

Accuracy evaluation:

    python evaluate_metrics.py --n 200

Results are saved in the `results/` folder. If the run stops partway through, run the same command again and it resumes from where it stopped.

## Limitations

- The model sometimes picks a column or table that looks right but isn't, and the query runs fine but answers the wrong question. Always check the SQL.
- Uploaded files are stored in a temporary folder on the server and disappear when the server restarts.
- The uploaded-file feature is built for one user at a time. Don't deploy it publicly without adding per-user storage.
- Excel `.xls` files aren't supported. Save as `.xlsx`.
- Difficulty levels in the evaluation are a simple rule, not Spider's official hardness measure.

## What I'd add next

Measuring latency and token cost per question, adding a few-shot example set to the prompt, and trying a retry step where the database error goes back to the model. Each of these would be a small change in `core.py`.

## Credits

Spider dataset by Yu et al. (Yale). Superstore sales data from Kaggle.