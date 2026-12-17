# Smart Irrigation Alert Engine (KRR-A11)

Sudais Kamran, 16024. BS Artificial Intelligence, 5th Semester.

A small rule-based system that decides when to water a field and explains why. It uses 21 IF–THEN rules with forward chaining. Backward chaining is included for comparison.

## Files

| File | Purpose |
|---|---|
| engine.py | Forward chaining, backward chaining, "why not" |
| rules.py | Crop groups and the 21 rules |
| data.py | Reads the dataset and adds simulated readings |
| main.py | Examples, 14 tests, comparison |
| app.py | Streamlit dashboard |
| data/ | Kaggle Crop Recommendation Dataset (from a public GitHub copy) |
| outputs/ | Saved program outputs |

## Run

```
python main.py          example T5 with full explanation
python main.py T4       any example from T1 to T14
python main.py test     all tests
python main.py loop     loop test
python main.py compare  2,200 situations
```

Dashboard:

```
pip install -r requirements.txt
streamlit run app.py
```
