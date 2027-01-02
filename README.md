# Breathing Easier: forecasting Poor air-quality days in Indian metros

**Live website: [breathing-easier.streamlit.app](https://breathing-easier.streamlit.app)**

A Streamlit website that tells the full story of our Business Analytics project and lets you explore the data.

**Question:** can a city, hospital, school or company get a reliable bad-air warning one day earlier, using data the government already publishes?

**Problem → Dataset → Workflow → Method → Model → Results → Insights → Impact**

## Results

The models learned from 2019–2023. We first tested them on 2024–2025. Then we locked them and tested **once** on 2026, a year we had never looked at.

| | 2024–2025: model | 2024–2025: simple guess | **2026: model** | 2026: simple guess |
|---|---|---|---|---|
| Bad-air days caught (recall) | 88% | 85% | **81%** | 80% |
| Warnings that were right (precision) | 89% | 85% | **81%** | 79% |
| Missed bad days | 58 | 73 | **45** | 49 |
| False alarms | 53 | 73 | **45** | 51 |
| PM2.5 forecast error (RMSE, µg/m³) | 20.8 (16% lower) | 24.8 | **19.4** (21% lower) | 24.5 |

The simple guess is "tomorrow will be the same as today".

**Please read these with care.**

- The PM2.5 forecast is clearly better than the simple guess (likely range in 2026: 12% to 29%).
- The bad-day warning is only slightly better in 2026, and the gap could be chance.
- The warning caught 88% of bad days in Delhi, but only 60% in Kolkata. It is not proven outside Delhi.
- Chennai's PM2.5 sensor was stuck for most of 2026, and Mumbai's was silent from June to September.
- After the 2026 test had been run, we dropped its last 200 test days (1,218 before, 1,018 now): all of Mumbai, and Kolkata from 29 November. So the 2026 test covers four cities. On all days the result was 20.7% lower error and 81.2% of bad days caught.
- We looked at the 2024–2025 results twice, because we added evening readings after the first result. That is why we ran the 2026 test.

## Pages

| Page | What you will find |
|---|---|
| Overview | The problem, objectives, challenges and headline results |
| Dataset and workflow | Source, cleaning, feature engineering, first charts |
| Model and method | Models compared, time-based validation, settings, feature importance, live training |
| Results | The 2026 clean test, metrics, confusion matrices, forecast against reality, ROC curve, alarm-level slider |
| Insights dashboard | Filters by city, year and season; trends, causes, correlations; lockdown and Diwali; replay any forecast |
| How we tackled it | Problems found, decisions made, what improved the model |
| Conclusion and future | Findings, recommendations, limitations, next steps |

The **Dark mode** switch is in the sidebar. The site first follows your device's setting, then remembers your choice in your browser.

## Data

- **Source:** Central Pollution Control Board (CPCB), Government of India, [CAAQMS Data Repository](https://airquality.cpcb.gov.in/ccr/), downloaded 30 December 2026.
- **Coverage:** hourly readings, 2019–2025 for the study and 1 January to 29 December 2026 for the clean test, one station per city: Anand Vihar (Delhi), Victoria (Kolkata), Colaba (Mumbai), Velachery (Chennai), Silk Board (Bengaluru).
- **Last 200 rows dropped:** our professor asked us to drop the last 200 rows of the daily table and update every result. They were Mumbai, 15 June to 31 December 2025. The table went from 12,785 to 12,585 rows, and Mumbai's data now ends on 14 June 2025.
- This repository holds the **cleaned daily data**, not the raw hourly files (35 for 2019–2025, 5 for 2026). To rerun Notebook 1, download the raw files from CPCB and follow the steps inside it.

## Run it on your computer

You need Python 3.13. From the project folder:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Run the checks (they compare the app's numbers with the notebooks):

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

## Folder structure

```
streamlit_app.py         start here: page setup and menu
app_pages/               one file per page
core/
  config.py              names, colours (green to red = how harmful), paths
  data.py                loads data and results, calculates scores
  features.py            builds the model's clues (same as Notebook 4)
  model.py               trains the warning model (same as Notebook 4)
  charts.py              every chart
  ui.py                  KPI cards and page parts
  dark_mode.py           the "Dark mode" switch in the sidebar
data/                    cleaned daily data, forecasts and results
notebooks/               the six Google Colab notebooks, with outputs
tests/                   automatic checks
tools/extract_results.py copies result tables from the notebooks into data/
.streamlit/config.toml   colours of the light and dark themes
```

No result is typed by hand on the charts and KPI cards. They come from the notebooks' output files.

## Put it on GitHub

**In the browser (easiest)**

1. Sign in at [github.com](https://github.com) and choose **New repository**. Name it, for example, `breathing-easier`. Do not add a README there.
2. On the empty repository page, choose **uploading an existing file**.
3. Drag in **everything inside this folder**, not the folder itself, so that `streamlit_app.py` is at the top level. Then **Commit changes**.
4. Check that the `.streamlit` folder is there. Some computers hide names that start with a dot. If it is missing, the app still works, only with default colours.

**With Git**

```bash
git init -b main
git add .
git commit -m "Breathing Easier: Streamlit project showcase"
git remote add origin https://github.com/YOUR-USERNAME/breathing-easier.git
git push -u origin main
```

## Deploy on Streamlit Community Cloud (free)

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. Choose **Create app**, then deploy from GitHub.
3. Repository: `YOUR-USERNAME/breathing-easier`. Branch: `main`. Main file: `streamlit_app.py`.
4. In **Advanced settings**, choose **Python 3.13**. No secrets are needed.
5. Choose **Deploy**. Later pushes to GitHub update the site automatically.

**If something goes wrong**

| Problem | Fix |
|---|---|
| "Main module does not exist" | `streamlit_app.py` is not at the top level. Move the files up one folder |
| Error while installing packages | Check that Python 3.13 was chosen in Advanced settings |
| "This app has gone to sleep" | Normal after some days without visitors. Click the button to wake it |

## Limitations

One station per city; no weather forecast; the warning comes at the end of the day; the warning is not proven outside Delhi; our AQI is close to the official one but not identical. Patterns are not proof of cause. This is a study project, not an official air-quality service.
