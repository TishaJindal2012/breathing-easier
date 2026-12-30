"""Trains the chosen warning model (Logistic Regression) from the daily data. Same recipe as Notebook 4, section 5."""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from core.data import scores
from core.features import build

C_OPTIONS = (0.01, 0.1, 1)       # regularisation settings tried
WANT_RECALL = 0.85               # the alarm level must catch at least this share on the validation years


def make_model(numeric, C):
    numbers = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    prep = ColumnTransformer([("n", numbers, numeric), ("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["city"])])
    return make_pipeline(prep, LogisticRegression(C=C, class_weight="balanced", max_iter=3000))


def train(daily: pd.DataFrame) -> dict:
    """Pick C and the alarm level on 2021-2023, fit on 2019-2023, then score 2024-2025."""
    df, X = build(daily)
    numeric = [c for c in X.columns if c != "city"]
    year = (df.date + pd.Timedelta(days=1)).dt.year
    ok = X.pm25.notna() & X.aqi.notna() & df.poor_next.notna()
    tr, te = ok & (year <= 2023), ok & year.between(2024, 2025)
    Xtr, ytr, Xte, yte = X[tr], df.poor_next[tr].astype(int), X[te], df.poor_next[te].astype(int)

    tried = {}
    for C in C_OPTIONS:
        p = pd.Series(np.nan, index=Xtr.index)
        for v in (2021, 2022, 2023):                      # always learn from the past, check on the next year
            past, now = year[Xtr.index] < v, year[Xtr.index] == v
            m = clone(make_model(numeric, C)).fit(Xtr[past], ytr[past])
            p[now] = m.predict_proba(Xtr[now])[:, 1]
        p = p.dropna()
        tried[C] = (average_precision_score(ytr[p.index], p), p)
    best = max(tried, key=lambda C: tried[C][0])
    p = tried[best][1]
    _, rec, thr = precision_recall_curve(ytr[p.index], p)
    level = float(thr[np.where(rec[:-1] >= WANT_RECALL)[0].max()])

    model = make_model(numeric, best).fit(Xtr, ytr)
    prob = model.predict_proba(Xte)[:, 1]
    out = scores(yte, prob >= level)
    out.update(C=best, alarm_level=level, validation_ap={C: s for C, (s, _) in tried.items()}, auc=float(roc_auc_score(yte, prob)),
               n_train=len(Xtr), n_test=len(Xte), n_features=len(numeric),
               test=pd.DataFrame({"city": df.city[te], "date": df.date[te], "actual": yte, "probability": prob}).reset_index(drop=True))
    return out
