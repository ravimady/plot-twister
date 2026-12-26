"""Plot Twister, episode 1: same AI, same data, two ways of asking.

Run:  python worked_example.py
Reads data/bank.csv, prints every number in the video, and writes the sheets in results/.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

HERE = Path(__file__).parent
OUT = HERE / "results"
COST_PER_CALL = 10      # example figure, change it
VALUE_PER_YES = 100     # example figure, change it


def new_model():
    return XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8,
                         colsample_bytree=0.8, enable_categorical=True, tree_method="hist",
                         random_state=42)


def chance_of_yes(model, X):
    return model.predict_proba(X)[:, 1]


# Step 1. Load past calls. Each row is one customer; "y" is whether they said yes.
df = pd.read_csv(HERE / "data" / "bank.csv", sep=";").drop_duplicates().reset_index(drop=True)
y = (df.pop("y") == "yes").astype(int)
for col in df.select_dtypes(exclude="number"):
    df[col] = df[col].astype("category")

# Step 2. Learn from 75% of customers, test on the other 25%.
X_train, X_test, y_train, y_test = train_test_split(df, y, test_size=0.25, stratify=y, random_state=42)
actual = y_test.values

# Step 3. Model A: "Build the most accurate model." It gets every column.
model_a = new_model().fit(X_train, y_train)
a_testing = chance_of_yes(model_a, X_test)

# Step 4. Use model A for tomorrow's calls. Nobody has been called, so call length is 0.
a_tomorrow = chance_of_yes(model_a, X_test.assign(duration=0))

# Step 5. Model B: the business questions.
#   What do we know before we call?  -> not the call length, so drop it.
#   What does a call cost, and what is a yes worth?  -> call if chance > cost / value.
model_b = new_model().fit(X_train.drop(columns="duration"), y_train)
b_before_call = chance_of_yes(model_b, X_test.drop(columns="duration"))
cutoff = COST_PER_CALL / VALUE_PER_YES


# Step 6. Compare.
def result(name, call):
    calls, yeses = int(call.sum()), int(actual[call].sum())
    return {"approach": name, "accuracy": round(float((call == actual).mean()), 3), "calls": calls,
            "yeses": yeses, "profit": yeses * VALUE_PER_YES - calls * COST_PER_CALL}


summary = pd.DataFrame([
    result("A: most accurate, in testing (sees call length)", a_testing > 0.5),
    result("A: most accurate, before any call (length = 0)", a_tomorrow > 0.5),
    result("B: business questions, before any call", b_before_call > cutoff),
    result("Simple rule: call only past yeses", (X_test.poutcome == "success").values),
    result("Call everyone", np.ones(len(actual), bool)),
])

if __name__ == "__main__":
    print(f"{len(df):,} customers; {len(actual):,} in the test, {actual.sum():,} of them said yes\n")
    print(summary.to_string(index=False))

    OUT.mkdir(exist_ok=True)
    summary.to_csv(OUT / "summary.csv", index=False)
    people = X_test[["age", "job", "month", "poutcome", "duration"]].copy()
    people.insert(0, "customer", X_test.index + 1)
    people["said_yes"] = actual
    people["A_testing"], people["A_tomorrow"], people["B_before_call"] = (
        a_testing.round(6), a_tomorrow.round(6), b_before_call.round(6))
    people = people.sort_values("B_before_call", ascending=False)
    people.to_csv(OUT / "test_customers.csv", index=False)

    # The same comparison as a workbook with live formulas.
    wb = Workbook()
    s, c = wb.active, wb.create_sheet("customers")
    s.title = "summary"
    c.append(list(people.columns))
    for row in people.astype(object).itertuples(index=False):
        c.append([v.item() if hasattr(v, "item") else v for v in row])
    n = len(people) + 1
    rng = lambda col: f"customers!${col}$2:${col}${n}"
    s.append(["Change the yellow cells"])
    s.append(["Cost of one call ($)", COST_PER_CALL])
    s.append(["Value of one yes ($)", VALUE_PER_YES])
    s.append(["Call if the chance of yes is above", "=B2/B3"])
    s.append([])
    s.append(["Approach", "Calls", "Yeses", "Profit ($)", "Accuracy"])
    for name, col, cut in [("A: most accurate, in testing", "H", "0.5"),
                           ("A: most accurate, before any call", "I", "0.5"),
                           ("B: business questions, before any call", "J", "$B$4")]:
        r = s.max_row + 1
        s.append([name, f'=COUNTIF({rng(col)},">"&{cut})', f'=COUNTIFS({rng(col)},">"&{cut},{rng("G")},1)',
                  f"=C{r}*$B$3-B{r}*$B$2",
                  f'=(C{r}+COUNTIFS({rng(col)},"<="&{cut},{rng("G")},0))/COUNT({rng("G")})'])
        s[f"E{r}"].number_format = "0.0%"
        s[f"D{r}"].number_format = "#,##0"
    s["B4"].number_format = "0%"
    for cell in (*s[1], *s[6], *c[1]):
        cell.font = Font(bold=True)
    for ref in ("B2", "B3"):
        s[ref].fill = PatternFill("solid", fgColor="FFC21A")
    s.column_dimensions["A"].width = 42
    for col in "BCDE":
        s.column_dimensions[col].width = 13
    for col in "ABCDEFGHIJ":
        c.column_dimensions[col].width = 15
    c.freeze_panes = "A2"
    wb.save(OUT / "worked_example.xlsx")
