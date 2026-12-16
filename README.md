# Smart Irrigation Alert Engine (KRR-A11)

Sudais Kamran, 16024. BS Artificial Intelligence, 5th Semester. Knowledge Representation and Reasoning.

The program reads soil, weather and water-tank values, applies 49 IF–THEN rules by forward chaining, and gives one explained irrigation alert. A backward-chaining engine uses the same rules for comparison.

## Run it

Python 3.10 or newer. The console program needs no extra library.

```
python main.py demo T05     trace and explanation of one test case
python main.py test         16 test cases
python main.py loops        loop-prevention test
python main.py data         2,200 dataset scenarios
python main.py ask          type your own readings
python experiments.py       all numbers in the report (about 30 seconds)
```

Dashboard:

```
pip install -r requirements.txt
streamlit run app.py
```

## Put the dashboard online (free)

1. Create a new public repository on github.com and upload everything in this folder, so that `app.py` is at the top level.
2. Open share.streamlit.io and sign in with GitHub.
3. Click "Create app", choose the repository, and set the main file to `app.py`.
4. Choose a name in "App URL" if you want one, then click Deploy.
5. Copy the link that ends in `.streamlit.app` into the report (Section 7.7) and the slides.

## Files

| File | Purpose |
|---|---|
| engine.py | Forward engine, backward engine, explanations |
| knowledge_base.py | 49 rules and crop profiles |
| data_prep.py | Builds the scenarios from the dataset |
| test_cases.py | 16 cases with expected answers |
| main.py | Console program |
| experiments.py | Measurements for the report |
| app.py | Streamlit dashboard |
| outputs/ | Saved logs and results |

## Data

`data/Crop_recommendation.csv` is the Kaggle Crop Recommendation Dataset (atharvaingle), taken from a public GitHub copy. Crop, temperature and humidity are used. Soil moisture, tank level, rain and wind are simulated with seed 16024.
