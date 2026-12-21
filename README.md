# Football Match Predictor

A Flask web app that predicts the result of a football match (home win, draw or away win) for teams in Europe's big five leagues. The data refreshes itself every week and the model retrains on a schedule, so predictions stay current without manual work.

## How it works

**Data.** A weekly scraper collects match statistics from FBref, and Elo ratings come from ClubElo. A merge script joins them into one match history (`merged_matches.csv.gz`).

**Features.** For each fixture, the app builds the following from the most recent matches:

| Feature | Meaning |
|---|---|
| Home Elo, Away Elo | Current Elo rating of each team |
| Home form, Away form | Points from the last 5 matches |
| Away win rate | Away team's win rate over its last 3 matches |
| Home shots, Away shots | Average shots over the last 3 matches |
| Away shots on target | Average shots on target over the last 3 away matches |
| Team identity | Encoded home and away team |

**Model.** An XGBoost classifier trained with a chronological 80/20 split, so the model is always tested on matches that come after the ones it learned from.

**Automation.** On Render, two scheduled jobs keep it up to date (see `render.yaml`):
- every Monday the scraper and merge script refresh the data
- roughly every five weeks `train_model.py` retrains the model

## API

| Route | Method | What it does |
|---|---|---|
| `/` | GET | Web interface |
| `/predict` | POST | Predicts a fixture. Body: `{"home_team": "Arsenal", "away_team": "Chelsea"}`. Returns the predicted result, the probability of each outcome and the features used |
| `/historical` | POST | Looks up past meetings between two teams |
| `/health` | GET | Reports whether the model and feature compiler loaded |

## Running locally

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py                   # open http://localhost:5000
```

The trained model is already in `models/`, so the app works straight away. To rebuild everything from scratch:

```bash
python big5_scraper_weekly.py   # scrape the latest matches (needs Chrome for Selenium)
python improved_merge_script.py # merge match stats with Elo ratings
python train_model.py           # retrain and save the model
```

## Project structure

```
app.py                    Flask app and API routes
feature_compiler.py       Builds model features for a fixture from match history
train_model.py            Trains the XGBoost model and saves it to models/
big5_scraper_weekly.py    Weekly FBref scraper
improved_merge_script.py  Merges match stats and Elo ratings
render.yaml               Render web service and scheduled jobs
templates/, static/       Front end
```

## Author

Peter Quadri
