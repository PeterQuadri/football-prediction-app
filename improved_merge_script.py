import pandas as pd
import numpy as np
import json
import gzip
import shutil
import os
from datetime import datetime

# ==== CONFIG ====
csv1 = r"D:\DOCUMENTS\RAIN\AIML\First_semester\Project\fbproject\Matches.csv"
csv2 = r"D:\DOCUMENTS\RAIN\AIML\First_semester\big5_leagues_2025_26_features.csv"
output_csv = "merged_matches.csv"
output_csv_gz = "merged_matches.csv.gz"

# ==== COMPREHENSIVE NAME MAPPING ====
# This maps ALL variations to a canonical name
name_standardization = {
    # Premier League
    "Man United": "Manchester United",
    "Man City": "Manchester City",
    "Manchester Utd": "Manchester United",
    "Brighton": "Brighton and Hove Albion",
    "Newcastle": "Newcastle United",
    "Newcastle Utd": "Newcastle United",
    "West Ham": "West Ham United",
    "Leeds": "Leeds United",
    "Tottenham": "Tottenham Hotspur",
    "Wolves": "Wolverhampton Wanderers",
    "Nottm Forest": "Nottingham Forest",
    "Nott'm Forest": "Nottingham Forest",
    
    # Bundesliga
    "M'gladbach": "Borussia Monchengladbach",
    "MGladbach": "Borussia Monchengladbach",
    "Monchengladbach": "Borussia Monchengladbach",
    "Ein Frankfurt": "Eintracht Frankfurt",
    "FC Köln": "FC Koln",
    "Köln": "FC Koln",
    "Koln": "FC Koln",
    "Mainz": "Mainz 05",
    "RB Leipzig": "RB Leipzig",
    "Leverkusen": "Bayer Leverkusen",
    "Hamburger SV": "Hamburg",
    "St. Pauli": "St Pauli",
    "St Pauli": "St Pauli",
    
    # La Liga
    "Ath Madrid": "Atletico Madrid",
    "Atlético Madrid": "Atletico Madrid",
    "Ath Bilbao": "Athletic Bilbao",
    "Athletic Club": "Athletic Bilbao",
    "Betis": "Real Betis",
    "Sociedad": "Real Sociedad",
    "Celta": "Celta Vigo",
    "Espanol": "Espanyol",
    "Vallecano": "Rayo Vallecano",
    "Alavés": "Alaves",
    
    # Serie A
    "Internazionale": "Inter Milan",
    "Inter": "Inter Milan",
    "Verona": "Hellas Verona",
    "Hellas Verona": "Hellas Verona",
    
    # Ligue 1
    "Paris S-G": "Paris Saint-Germain",
    "Paris SG": "Paris Saint-Germain",
    "Paris Saint Germain": "Paris Saint-Germain",
    "PSG": "Paris Saint-Germain",
    "Paris FC": "Paris FC",
    "Le Havre": "Le Havre",
}

print("=" * 70)
print("ENHANCED DATASET MERGER WITH NAME STANDARDIZATION")
print("=" * 70)

# ==== LOAD FILES ====
print("\n[1/6] Loading datasets...")

# Load old dataset from gzip if it exists, otherwise from CSV
if os.path.exists(output_csv_gz):
    print(f"   Loading existing merged data from {output_csv_gz}...")
    with gzip.open(output_csv_gz, "rt") as f:
        df1 = pd.read_csv(f, low_memory=False)
elif os.path.exists(csv1):
    print(f"   Loading from {csv1}...")
    df1 = pd.read_csv(csv1, low_memory=False)
else:
    raise FileNotFoundError(f"Could not find {output_csv_gz} or {csv1}")

df2 = pd.read_csv(csv2, low_memory=False)

print(f"   Old dataset: {df1.shape}")
print(f"   New dataset: {df2.shape}")

# ==== STEP 1: Rename columns in df2 to match df1 naming ====
print("\n[2/6] Standardizing column names...")
rename_map = {
    "Date": "MatchDate",
    "Home": "HomeTeam",
    "Away": "AwayTeam",
    "League": "Division"
}

df2 = df2.rename(columns=rename_map)

# Add FTHG and FTAG if they exist in the new data
if 'FTHG' not in df2.columns and 'FTAG' not in df2.columns:
    print("   ⚠️ Warning: No score data (FTHG/FTAG) in new dataset")
    df2['FTHome'] = None
    df2['FTAway'] = None
else:
    df2 = df2.rename(columns={'FTHG': 'FTHome', 'FTAG': 'FTAway'})

# ==== STEP 2: Standardize ALL team names ====
print("\n[3/6] Standardizing team names...")

def standardize_name(name):
    """Apply standardization mapping"""
    if pd.isna(name):
        return name
    name_str = str(name).strip()
    return name_standardization.get(name_str, name_str)

# Standardize in both datasets
for col in ['HomeTeam', 'AwayTeam']:
    if col in df1.columns:
        df1[col] = df1[col].apply(standardize_name)
    if col in df2.columns:
        df2[col] = df2[col].apply(standardize_name)

print(f"   ✓ Standardized team names")

# Show unique teams from new dataset
new_teams = pd.concat([df2['HomeTeam'], df2['AwayTeam']]).unique()
print(f"\n   Teams in new dataset ({len(new_teams)}):")
for team in sorted(new_teams)[:10]:
    print(f"      • {team}")
if len(new_teams) > 10:
    print(f"      ... and {len(new_teams) - 10} more")

# ==== STEP 3: Align columns ====
print("\n[4/6] Aligning columns...")

# Add missing columns to df2 with None
missing_in_df2 = set(df1.columns) - set(df2.columns)
print(f"   Adding {len(missing_in_df2)} missing columns to new dataset")

for col in missing_in_df2:
    df2[col] = None

# Reorder df2 columns to match df1
df2 = df2[df1.columns]

# ==== STEP 4: Convert dates and merge ====
print("\n[5/6] Merging datasets...")

df1['MatchDate'] = pd.to_datetime(df1['MatchDate'], errors='coerce')
df2['MatchDate'] = pd.to_datetime(df2['MatchDate'], errors='coerce')

# Concatenate
merged = pd.concat([df1, df2], ignore_index=True)

# Sort by date
merged = merged.sort_values('MatchDate', ascending=False)

# Check for duplicates before removing
print(f"\n   Before deduplication: {len(merged)} matches")

# Show some duplicates if they exist
duplicates = merged[merged.duplicated(subset=['MatchDate', 'HomeTeam', 'AwayTeam'], keep=False)]
if len(duplicates) > 0:
    print(f"   Found {len(duplicates)} duplicate entries")
    print("\n   Sample duplicates:")
    sample_dupes = duplicates.head(4)[['MatchDate', 'HomeTeam', 'AwayTeam', 'FTResult']]
    for idx, row in sample_dupes.iterrows():
        print(f"      {row['MatchDate'].date()}: {row['HomeTeam']} vs {row['AwayTeam']} ({row['FTResult']})")

# Drop duplicates (keep first = most recent/complete)
merged = merged.drop_duplicates(subset=['MatchDate', 'HomeTeam', 'AwayTeam'], keep='first')

print(f"   After deduplication: {len(merged)} matches")

# Sort chronologically for final output
merged = merged.sort_values('MatchDate', ascending=True)

# ==== STEP 5: Data quality analysis ====
print("\n[6/6] Data quality analysis...")

print(f"\n   Date range: {merged['MatchDate'].min()} to {merged['MatchDate'].max()}")

# Check recent data (2024+)
recent_data = merged[merged['MatchDate'] >= '2024-01-01']
print(f"\n   ✓ Matches from 2024 onwards: {len(recent_data)}")

# Check matches by year
merged['Year'] = merged['MatchDate'].dt.year
print("\n   Matches per year:")
year_counts = merged['Year'].value_counts().sort_index()
for year, count in year_counts.tail(6).items():
    print(f"      {year}: {count} matches")

# Check for missing critical data
print("\n   Data completeness for recent matches (2024+):")
if len(recent_data) > 0:
    critical_cols = ['FTResult', 'FTHome', 'FTAway', 'HomeShots', 'AwayShots']
    for col in critical_cols:
        if col in recent_data.columns:
            non_null = recent_data[col].notna().sum()
            pct = (non_null / len(recent_data)) * 100
            print(f"      {col}: {non_null}/{len(recent_data)} ({pct:.1f}%)")

# Show sample of recent matches
print("\n   Sample recent matches:")
sample = recent_data.head(10)[['MatchDate', 'HomeTeam', 'AwayTeam', 'FTHome', 'FTAway', 'FTResult']]
for idx, row in sample.iterrows():
    score = f"{row['FTHome']}-{row['FTAway']}" if pd.notna(row['FTHome']) else "N/A"
    print(f"      {row['MatchDate'].date()}: {row['HomeTeam']} {score} {row['AwayTeam']} ({row['FTResult']})")

# ==== STEP 6: Save result ====
print(f"\n{'=' * 70}")
print("SAVING MERGED DATASET")
print(f"{'=' * 70}")

merged = merged.drop(columns=['Year'], errors='ignore')

# Save uncompressed CSV
merged.to_csv(output_csv, index=False)
print(f"\n✓ Saved uncompressed file: {output_csv}")

# Compress it
print(f"🗜️  Compressing to {output_csv_gz}...")
with open(output_csv, "rb") as f_in:
    with gzip.open(output_csv_gz, "wb") as f_out:
        shutil.copyfileobj(f_in, f_out)

print(f"✓ Saved compressed file: {output_csv_gz}")

# Clean up uncompressed file
os.remove(output_csv)
print(f"🗑️  Removed temporary file: {output_csv}")

print(f"\n✅ Merge complete! Final compressed file: '{output_csv_gz}'")
print(f"   Total matches: {len(merged)}")
print(f"   Unique teams: {len(pd.concat([merged['HomeTeam'], merged['AwayTeam']]).unique())}")

# Get file sizes
gz_size = os.path.getsize(output_csv_gz) / (1024 * 1024)  # MB
print(f"   Compressed file size: {gz_size:.2f} MB")

# Final verification
print(f"\n{'=' * 70}")
print("VERIFICATION")
print(f"{'=' * 70}")

# Test a few recent teams to see if they're searchable
test_teams = ['Manchester City', 'Liverpool', 'Barcelona', 'Bayern Munich']
print("\n   Testing team name searchability:")
for team in test_teams:
    home_matches = merged[merged['HomeTeam'] == team]
    away_matches = merged[merged['AwayTeam'] == team]
    total = len(home_matches) + len(away_matches)
    recent = len(merged[(merged['HomeTeam'] == team) | (merged['AwayTeam'] == team)][merged['MatchDate'] >= '2024-01-01'])
    if total > 0:
        print(f"      ✓ {team}: {total} matches ({recent} in 2024+)")
    else:
        print(f"      ✗ {team}: No matches found")

print("\n" + "=" * 70)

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

# Update data timestamp and record count
status["last_data_update"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#status["data_records"] = len(merged)

# Save updated status
with open(status_file, "w") as f:
    json.dump(status, f, indent=4)

print(f"\n✓ Updated {status_file}")
