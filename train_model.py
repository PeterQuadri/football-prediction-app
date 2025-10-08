import pandas as pd
import numpy as np
import gzip
from sklearn.preprocessing import LabelEncoder
import xgboost as xgb
import pickle
import os
import json
from datetime import datetime

# Load the data from compressed file
print("Loading data from merged_matches.csv.gz...")
with gzip.open("merged_matches.csv.gz", "rt") as f:
    df = pd.read_csv(f)

print(f"✓ Loaded {len(df)} matches from compressed file")

# Filter for big 5 leagues from 2017 onwards
df['MatchDate'] = pd.to_datetime(df['MatchDate'])
df_2017 = df[df['MatchDate'] >= "2017-01-01"]
big5 = ['E0', 'SP1', 'I1', 'D1', 'F1']
df_big5 = df_2017[df_2017['Division'].isin(big5)].reset_index(drop=True)

print(f"✓ Filtered to {len(df_big5)} matches from Big 5 leagues (2017+)")

# Drop unnecessary columns
df_big5 = df_big5.drop(['MatchTime', 'Division', 'HTResult', 'HTHome', 'HTAway'], axis=1, errors='ignore')

# Drop rows with missing shots data
df_big5 = df_big5.dropna(subset=['HomeShots'])

# Fill missing Elo values with team median
df_big5['HomeElo'] = df_big5.groupby('HomeTeam')['HomeElo'].transform(lambda x: x.fillna(x.median()))
df_big5['AwayElo'] = df_big5.groupby('AwayTeam')['AwayElo'].transform(lambda x: x.fillna(x.median()))

# Standardize team names
name_map = {
    "Nottm Forest": "Nottingham Forest",
    "Nott'm Forest": "Nottingham Forest",
    "MGladbach": "Borussia Monchengladbach",
    "M'gladbach": "Borussia Monchengladbach",
    "Espanol": "Espanyol",
    "Ein Frankfurt": "Eintracht Frankfurt",

    # Premier League variations
    "Brighton": "Brighton and Hove Albion",
    "Newcastle": "Newcastle United",
    "West Ham": "West Ham United",
    "Leeds": "Leeds United",
    "Man United": "Manchester United",
    "Man City": "Manchester City",
    "Tottenham": "Tottenham Hotspur",
    "Wolves": "Wolverhampton Wanderers"
}
df_big5["HomeTeam"] = df_big5["HomeTeam"].replace(name_map)
df_big5["AwayTeam"] = df_big5["AwayTeam"].replace(name_map)

print(f"✓ Standardized team names")

# Encode teams
all_teams = np.unique(df_big5[["HomeTeam", "AwayTeam"]].values)
encoder = LabelEncoder()
encoder.fit(all_teams)

df_big5["home_encoded"] = encoder.transform(df_big5["HomeTeam"])
df_big5["away_encoded"] = encoder.transform(df_big5["AwayTeam"])

print(f"✓ Encoded {len(all_teams)} unique teams")

# Calculate rolling averages for shots
df_big5['HomeShots3'] = df_big5.groupby('HomeTeam')['HomeShots'].transform(
    lambda x: x.shift().rolling(3, min_periods=1).mean()
)
df_big5['AwayShots3'] = df_big5.groupby('AwayTeam')['AwayShots'].transform(
    lambda x: x.shift().rolling(3, min_periods=1).mean()
)
df_big5['AwayTarget3'] = df_big5.groupby('AwayTeam')['AwayTarget'].transform(
    lambda x: x.shift().rolling(3, min_periods=1).mean()
)

# Calculate win rate
df_big5['HomeWin'] = (df_big5['FTResult'] == 'H').astype(int)
df_big5['AwayWin'] = (df_big5['FTResult'] == 'A').astype(int)

df_big5['AwayWinRate3'] = df_big5.groupby('AwayTeam')['AwayWin'].transform(
    lambda x: x.shift().rolling(3, min_periods=1).mean()
)

print(f"✓ Calculated rolling features")

# Drop rows with missing rolling features
df_big5 = df_big5.dropna(subset=['HomeShots3', 'AwayShots3', 'AwayTarget3', 'AwayWinRate3']).reset_index(drop=True)

print(f"✓ Final dataset: {len(df_big5)} matches after cleaning")

# Encode target variable
le_target = LabelEncoder()
df_big5['FTResult_encoded'] = le_target.fit_transform(df_big5['FTResult'])

# Select features for training
feature_cols = ['HomeElo', 'AwayElo', 'Form5Home', 'Form5Away', 
                'home_encoded', 'away_encoded', 'AwayWinRate3', 
                'HomeShots3', 'AwayShots3', 'AwayTarget3']

X = df_big5[feature_cols]
y = df_big5['FTResult_encoded']

# Split data (80/20 chronological split)
split_idx = int(len(X) * 0.8)
X_train, X_test = X[:split_idx], X[split_idx:]
y_train, y_test = y[:split_idx], y[split_idx:]

print(f"\n📊 Training set: {len(X_train)} matches")
print(f"📊 Test set: {len(X_test)} matches")

# Train the model (based on best parameters from your notebook)
print("\n🤖 Training XGBoost model...")
model = xgb.XGBClassifier(
    objective='multi:softprob',
    num_class=3,
    max_depth=3,
    learning_rate=0.3,
    n_estimators=100,
    subsample=0.8,
    random_state=42
)

model.fit(X_train, y_train)

# Create models directory if it doesn't exist
os.makedirs('models', exist_ok=True)

# Save the model
with open('models/football_predictor.pkl', 'wb') as f:
    pickle.dump(model, f)

# Save the encoders
with open('models/team_encoder.pkl', 'wb') as f:
    pickle.dump(encoder, f)

with open('models/result_encoder.pkl', 'wb') as f:
    pickle.dump(le_target, f)

# Save team name mapping
with open('models/team_name_map.pkl', 'wb') as f:
    pickle.dump(name_map, f)

# Calculate accuracies
train_accuracy = model.score(X_train, y_train)
test_accuracy = model.score(X_test, y_test)

print("\n" + "=" * 70)
print("✅ MODEL TRAINING COMPLETE")
print("=" * 70)
print(f"\n📈 Training accuracy: {train_accuracy:.4f}")
print(f"📈 Test accuracy: {test_accuracy:.4f}")
print(f"\n💾 Model saved to: models/football_predictor.pkl")
print(f"💾 Encoders saved to: models/")

# Update status.json
status_file = "status.json"

if os.path.exists(status_file):
    with open(status_file, "r") as f:
        status = json.load(f)
else:
    status = {
        "last_data_update": "Not available",
        "last_model_update": "Not available"
    }

status["last_model_update"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#status["model_accuracy"] = f"{test_accuracy:.2%}"

with open(status_file, "w") as f:
    json.dump(status, f, indent=4)

print(f"\n✓ Updated {status_file}")
print("=" * 70)