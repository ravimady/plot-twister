# 92% accurate. It told the bank to call nobody.

The full worked example behind Plot Twister episode 1. A bank wants to know which customers to call. The same AI is asked in two ways:

- **A:** "Build the most accurate model."
- **B:** the same, plus three business questions: What do we know *before* we call? What does a call cost? What is a yes worth?

| On 10,294 test customers | Accuracy | Calls | Yeses | Profit |
|---|---|---|---|---|
| A, in testing | 91.7% | 950 | 627 | $53,200 |
| **A, before any call is made** | 88.7% | **0** | **0** | **$0** |
| **B, before any call is made** | 82.0% | 2,263 | **784** | **$55,770** |
| Simple rule: call only past yeses | 89.6% | 341 | 214 | $17,990 |
| Call everyone | 11.3% | 10,294 | 1,160 | $13,060 |

## Why A fails

Its best clue is `duration`, how long the call lasted. People who say yes stay on the phone. But the bank needs to choose who to call *before* the call, when there is no length yet. It's a great predictor that you can't act on.

## Run it

```bash
pip install -r requirements.txt
```

```bash
python worked_example.py
```

## Files

| File | What it is |
|---|---|
| `data/bank.csv` | The raw data, separated by semicolons |
| `worked_example.py` | The example, in six numbered steps |
| `results/worked_example.xlsx` | The comparison with live formulas. Change the cost of a call or the value of a yes and see what happens |
| `results/test_customers.csv` | Every test customer with each model's score and the real answer |
| `results/summary.csv` | The table above |

## Good to know

- The $10 per call and $100 per yes are example figures, not the bank's.
- "Call nobody" is what A says when call length is entered as 0. If it's left blank, A says to call almost everyone. Neither is useful.
- The test customers were picked at random. When we trained on earlier calls and tested on later ones, customers said yes much more often and simply calling everyone made slightly more than B. A model that wins today still needs checking tomorrow.

## Data credit

UCI Bank Marketing dataset. S. Moro, P. Cortez and P. Rita, "A Data-Driven Approach to Predict the Success of Bank Telemarketing", *Decision Support Systems*, 2014. Downloaded from a [public copy on GitHub](https://github.com/selva86/datasets).
