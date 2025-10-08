"""
FBref Weekly Scraper for Big 5 Leagues (2025-2026)
Scrapes only matches from the last 7 days and merges with existing data
Rolling features calculated AFTER merging with historical data

Leagues: Premier League, La Liga, Serie A, Bundesliga, Ligue 1

Dependencies:
pip install selenium pandas beautifulsoup4 lxml requests scikit-learn

Also need: Chrome browser + ChromeDriver
"""

import time
import random
import pandas as pd
import numpy as np
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from sklearn.preprocessing import LabelEncoder
from datetime import datetime, timedelta
import warnings
import os
warnings.filterwarnings('ignore')

# ==================== CONFIG ====================
LEAGUES = {
    'Premier League': {
        'url': 'https://fbref.com/en/comps/9/Premier-League-Stats',
        'comp_name': 'Premier League',
        'country': 'England'
    },
    'La Liga': {
        'url': 'https://fbref.com/en/comps/12/La-Liga-Stats',
        'comp_name': 'La Liga',
        'country': 'Spain'
    },
    'Serie A': {
        'url': 'https://fbref.com/en/comps/11/Serie-A-Stats',
        'comp_name': 'Serie A',
        'country': 'Italy'
    },
    'Bundesliga': {
        'url': 'https://fbref.com/en/comps/20/Bundesliga-Stats',
        'comp_name': 'Bundesliga',
        'country': 'Germany'
    },
    'Ligue 1': {
        'url': 'https://fbref.com/en/comps/13/Ligue-1-Stats',
        'comp_name': 'Ligue 1',
        'country': 'France'
    }
}

OUTPUT_FILE = "big5_leagues_2025_26_features.csv"

# For weekly updates: only scrape matches from the last 7 days
LAST_WEEK_START = datetime.now() - timedelta(days=7)
LAST_WEEK_END = datetime.now()

# Chrome options
options = Options()
options.add_argument("--headless")
options.add_argument("--disable-gpu")
options.add_argument("--no-sandbox")
options.add_argument("start-maximized")
options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                     "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

print("=" * 70)
print("BIG 5 LEAGUES WEEKLY SCRAPER (2025-2026)")
print("=" * 70)
print(f"Scraping matches from {LAST_WEEK_START.strftime('%Y-%m-%d')} to {LAST_WEEK_END.strftime('%Y-%m-%d')}")

# ==================== UTILITY FUNCTIONS ====================
def normalize_team_name(name: str) -> str:
    """Normalize team names for matching"""
    if pd.isna(name):
        return name
    s = str(name).strip()
    replacements = {
        # Premier League
        "Nott'm Forest": "Nottingham Forest",
        "Nottm Forest": "Nottingham Forest",
        "Manchester Utd": "Manchester United",
        "Newcastle Utd": "Newcastle United",
        "Tottenham": "Tottenham Hotspur",
        "Wolves": "Wolverhampton Wanderers",
        "West Ham": "West Ham United",
        "Brighton": "Brighton and Hove Albion",
        "Leicester": "Leicester City",
        "Ipswich": "Ipswich Town",
        # Bundesliga
        "M'gladbach": "Borussia Monchengladbach",
        "MGladbach": "Borussia Monchengladbach",
        "Ein Frankfurt": "Eintracht Frankfurt",
        "FC Köln": "FC Koln",
        "Köln": "Koln",
        # La Liga
        "Athletic Club": "Athletic Bilbao",
        "Atlético Madrid": "Atletico Madrid",
        "Alavés": "Alaves",
        # Serie A
        "Internazionale": "Inter Milan",
        # Ligue 1
        "Paris S-G": "Paris Saint-Germain",
        "Paris SG": "Paris Saint-Germain"
    }
    return replacements.get(s, s)

def fetch_clubelo_team(team_name):
    """Fetch Elo history for a single team from ClubElo API"""
    import requests
    url = f"http://api.clubelo.com/{team_name.replace(' ', '%20')}"
    try:
        df = pd.read_csv(url)
        df['team'] = team_name
        df['date'] = pd.to_datetime(df['From'])
        df['elo'] = df['Elo']
        return df[['date', 'team', 'elo']]
    except Exception as e:
        return pd.DataFrame(columns=['date','team','elo'])

# ==================== SCRAPING FUNCTION ====================
def scrape_league(league_name, league_config, driver):
    """Scrape a single league - ONLY LAST WEEK'S MATCHES"""
    print(f"\n{'=' * 70}")
    print(f"SCRAPING {league_name.upper()} ({league_config['country']})")
    print(f"{'=' * 70}")
    
    league_url = league_config['url']
    comp_name = league_config['comp_name']
    
    all_matches = []
    
    try:
        driver.get(league_url)
        time.sleep(random.uniform(4, 7))
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        season_text = soup.select_one("h1").text.strip()
        print(f"📌 Found: {season_text}")
        
        standings_table = soup.select("table.stats_table")[0]
        links = [l.get("href") for l in standings_table.find_all("a")]
        links = [l for l in links if l and "/squads/" in l]
        team_urls = [f"https://fbref.com{l}" for l in links]
        
        print(f"✓ Found {len(team_urls)} teams\n")
        
        for idx, team_url in enumerate(team_urls, 1):
            team_name = team_url.split("/")[-1].replace("-Stats", "").replace("-", " ")
            print(f"   [{idx}/{len(team_urls)}] 🔹 Scraping {team_name}...")
            
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    driver.get(team_url)
                    time.sleep(random.uniform(5, 9))
                    data = driver.page_source
                    break
                except Exception as e:
                    if attempt < max_retries - 1:
                        print(f"      ⚠️ Timeout, retrying ({attempt + 1}/{max_retries})...")
                        time.sleep(random.uniform(10, 15))
                        continue
                    else:
                        print(f"      ❌ Failed after {max_retries} attempts. Skipping.")
                        continue
            
            try:
                matches = pd.read_html(data, match="Scores & Fixtures")[0]
            except ValueError:
                print(f"      ⚠️ No fixtures found. Skipping.")
                continue
            
            soup = BeautifulSoup(data, "html.parser")
            
            links = [l.get("href") for l in soup.find_all("a")]
            shooting_links = [l for l in links if l and "all_comps/shooting/" in l]
            
            if not shooting_links:
                print(f"      ⚠️ No shooting data link. Skipping.")
                continue
            
            for attempt in range(max_retries):
                try:
                    driver.get(f"https://fbref.com{shooting_links[0]}")
                    time.sleep(random.uniform(5, 9))
                    shooting_data = driver.page_source
                    break
                except Exception as e:
                    if attempt < max_retries - 1:
                        print(f"      ⚠️ Timeout on shooting data, retrying ({attempt + 1}/{max_retries})...")
                        time.sleep(random.uniform(10, 15))
                        continue
                    else:
                        print(f"      ❌ Failed to get shooting data. Skipping.")
                        continue
            
            try:
                shooting = pd.read_html(shooting_data, match="Shooting")[0]
                shooting.columns = shooting.columns.droplevel()
            except ValueError:
                print(f"      ⚠️ No shooting table. Skipping.")
                continue
            
            required_shooting = ["Date", "Sh", "SoT", "Dist", "FK", "PK", "PKatt"]
            for col in required_shooting:
                if col not in shooting.columns:
                    shooting[col] = pd.NA
            
            try:
                team_data = matches.merge(shooting[required_shooting], on="Date", how="left")
            except Exception as e:
                print(f"      ⚠️ Merge failed: {e}")
                continue
            
            # Filter only league matches
            team_data = team_data[team_data["Comp"] == comp_name].copy()
            
            # Filter only completed matches
            team_data = team_data[team_data['Result'].notna()].copy()
            
            # **KEY CHANGE: Filter for last week's matches only**
            team_data['Date'] = pd.to_datetime(team_data['Date'], errors='coerce')
            team_data = team_data[
                (team_data['Date'] >= LAST_WEEK_START) & 
                (team_data['Date'] <= LAST_WEEK_END)
            ].copy()
            
            if len(team_data) == 0:
                print(f"      ⚠️ No matches from last week. Skipping.")
                continue
            
            team_data["Team"] = team_name
            team_data["League"] = league_name
            team_data["Season"] = "2025-2026"
            
            all_matches.append(team_data)
            print(f"      ✓ Got {len(team_data)} matches from last week")
            
            time.sleep(random.uniform(8, 15))
        
    except Exception as e:
        print(f"❌ Error scraping {league_name}: {e}")
    
    return all_matches

# ==================== PROCESS DATA ====================
def process_league_data(all_matches, league_name):
    """Process raw match data into match pairs"""
    if not all_matches:
        print(f"⚠️ No matches scraped for {league_name}")
        return pd.DataFrame()
    
    print(f"\n📋 Processing {league_name} data...")
    
    raw_df = pd.concat(all_matches, ignore_index=True)
    print(f"✓ Total matches scraped: {len(raw_df)}")
    
    raw_df["Team"] = raw_df["Team"].apply(normalize_team_name)
    raw_df["Opponent"] = raw_df["Opponent"].apply(normalize_team_name)
    
    raw_df['Date'] = pd.to_datetime(raw_df['Date'], errors='coerce')
    raw_df = raw_df.dropna(subset=['Date']).sort_values('Date').reset_index(drop=True)
    
    raw_df['Venue'] = raw_df.get('Venue', 'Unknown')
    raw_df['IsHome'] = raw_df['Venue'].apply(lambda x: 1 if x == 'Home' else 0)
    raw_df['Opponent'] = raw_df.get('Opponent', 'Unknown')
    raw_df['Result'] = raw_df.get('Result', 'Unknown')
    
    def parse_score(row):
        score_str = row.get('Score', '')
        if pd.isna(score_str) or score_str == '':
            return pd.NA, pd.NA
        try:
            parts = str(score_str).split('–')
            if len(parts) == 2:
                return int(parts[0]), int(parts[1])
        except:
            pass
        return pd.NA, pd.NA
    
    raw_df[['GF', 'GA']] = raw_df.apply(lambda row: pd.Series(parse_score(row)), axis=1)
    
    stat_cols = {
        'Sh': 'Shots',
        'SoT': 'ShotsOnTarget', 
        'Dist': 'ShotDistance',
        'FK': 'FreeKicks',
        'PK': 'Penalties',
        'PKatt': 'PenaltiesAttempted'
    }
    
    for old_col, new_col in stat_cols.items():
        if old_col in raw_df.columns:
            raw_df[new_col] = pd.to_numeric(raw_df[old_col], errors='coerce')
        else:
            raw_df[new_col] = np.nan
    
    print(f"✓ Cleaned data: {len(raw_df)} valid matches")
    
    # Create match pairs
    matches_by_date_team = {}
    for idx, row in raw_df.iterrows():
        key = (row['Date'], row['Team'], row['Opponent'])
        matches_by_date_team[key] = row
    
    match_pairs = []
    processed_matches = set()
    
    for idx, row in raw_df.iterrows():
        if pd.isna(row['Date']) or pd.isna(row['Result']):
            continue
        
        if row['IsHome'] != 1:
            continue
        
        team = row['Team']
        opponent = row['Opponent']
        match_date = row['Date']
        
        match_id = tuple(sorted([team, opponent])) + (match_date,)
        if match_id in processed_matches:
            continue
        processed_matches.add(match_id)
        
        home_team = team
        away_team = opponent
        home_result = row['Result']
        
        away_key = (match_date, away_team, home_team)
        if away_key in matches_by_date_team:
            away_row = matches_by_date_team[away_key]
            away_shots = away_row['Shots']
            away_target = away_row['ShotsOnTarget']
        else:
            away_shots = row['GA'] * 3 if pd.notna(row['GA']) else np.nan
            away_target = row['GA'] if pd.notna(row['GA']) else np.nan
        
        if home_result == 'W':
            ft_result = 'H'
        elif home_result == 'L':
            ft_result = 'A'
        elif home_result == 'D':
            ft_result = 'D'
        else:
            ft_result = np.nan
        
        match_pairs.append({
            'Date': match_date,
            'Home': home_team,
            'Away': away_team,
            'League': league_name,
            'FTHG': row['GF'],
            'FTAG': row['GA'],
            'FTResult': ft_result,
            'HomeShots': row['Shots'],
            'AwayShots': away_shots,
            'HomeTarget': row['ShotsOnTarget'],
            'AwayTarget': away_target
        })
    
    matches_df = pd.DataFrame(match_pairs)
    matches_df = matches_df.sort_values('Date').reset_index(drop=True)
    
    print(f"✓ Created {len(matches_df)} unique matches")
    
    return matches_df

# ==================== ADD ELO & ENCODE ====================
def add_elo_and_encode(df):
    """Add Elo ratings and encode teams"""
    print(f"\n⚡ Adding Elo ratings...")
    
    all_teams = pd.concat([df['Home'], df['Away']]).unique()
    
    elo_list = []
    for team in all_teams:
        team_norm = normalize_team_name(team)
        elo_data = fetch_clubelo_team(team_norm)
        if not elo_data.empty:
            elo_list.append(elo_data)
    
    if elo_list:
        elo_df = pd.concat(elo_list, ignore_index=True)
        df['Date'] = pd.to_datetime(df['Date'])
        elo_df['date'] = pd.to_datetime(elo_df['date'])
        
        df = df.sort_values('Date').reset_index(drop=True)
        elo_df = elo_df.sort_values('date').reset_index(drop=True)
        
        home_elo = elo_df.rename(columns={'team':'Home','date':'elo_date','elo':'HomeElo'})
        df = pd.merge_asof(
            df,
            home_elo[['elo_date','Home','HomeElo']].sort_values('elo_date'),
            left_on='Date',
            right_on='elo_date',
            by='Home',
            direction='backward'
        )
        df = df.drop(columns=['elo_date'], errors='ignore')
        
        away_elo = elo_df.rename(columns={'team':'Away','date':'elo_date','elo':'AwayElo'})
        df = pd.merge_asof(
            df,
            away_elo[['elo_date','Away','AwayElo']].sort_values('elo_date'),
            left_on='Date',
            right_on='elo_date',
            by='Away',
            direction='backward'
        )
        df = df.drop(columns=['elo_date'], errors='ignore')
        
        median_elo = elo_df['elo'].median()
        df['HomeElo'] = df['HomeElo'].fillna(median_elo)
        df['AwayElo'] = df['AwayElo'].fillna(median_elo)
        
        print(f"✓ Added Elo ratings")
    else:
        df['HomeElo'] = 1500.0
        df['AwayElo'] = 1500.0
    
    # Encode teams
    print(f"\n🔢 Encoding team names...")
    all_teams = np.unique(df[['Home', 'Away']].values)
    le = LabelEncoder()
    le.fit(all_teams)
    df['home_encoded'] = le.transform(df['Home'])
    df['away_encoded'] = le.transform(df['Away'])
    print(f"✓ Encoded {len(all_teams)} teams")
    
    return df

# ==================== FORM CALCULATION ====================
def calculate_form(df):
    """Calculate rolling form features"""
    df = df.sort_values('Date').copy()
    all_teams_list = np.unique(df[['Home', 'Away']].values)
    
    df['Form5Home'] = np.nan
    df['Form5Away'] = np.nan
    df['WinStreak_Home'] = 0
    df['WinStreak_Away'] = 0
    df['HomeWinRate'] = np.nan
    df['AwayWinRate'] = np.nan
    
    for team in all_teams_list:
        home_matches = df[df['Home'] == team].copy()
        away_matches = df[df['Away'] == team].copy()
        all_team_matches = pd.concat([
            home_matches.assign(IsHome=1),
            away_matches.assign(IsHome=0)
        ]).sort_values('Date')
        
        for idx in home_matches.index:
            match_date = df.loc[idx, 'Date']
            prev = all_team_matches[all_team_matches['Date'] < match_date].tail(5)
            
            if len(prev) > 0:
                points = []
                for _, m in prev.iterrows():
                    if m['IsHome'] == 1:
                        result = m['FTResult']
                    else:
                        result = m['FTResult']
                        if result == 'H':
                            result = 'A'
                        elif result == 'A':
                            result = 'H'
                    
                    if result == 'H':
                        points.append(3)
                    elif result == 'D':
                        points.append(1)
                    else:
                        points.append(0)
                
                df.loc[idx, 'Form5Home'] = sum(points)
                
                streak = 0
                for _, m in prev.iloc[::-1].iterrows():
                    won = m['FTResult'] == 'H' if m['IsHome'] == 1 else m['FTResult'] == 'A'
                    if won:
                        streak += 1
                    else:
                        break
                df.loc[idx, 'WinStreak_Home'] = streak
                
                if len(prev) >= 3:
                    wins = sum(1 for _, m in prev.tail(3).iterrows() 
                              if (m['IsHome'] == 1 and m['FTResult'] == 'H') or 
                                 (m['IsHome'] == 0 and m['FTResult'] == 'A'))
                    df.loc[idx, 'HomeWinRate'] = wins / 3
        
        for idx in away_matches.index:
            match_date = df.loc[idx, 'Date']
            prev = all_team_matches[all_team_matches['Date'] < match_date].tail(5)
            
            if len(prev) > 0:
                points = []
                for _, m in prev.iterrows():
                    if m['IsHome'] == 0:
                        result = m['FTResult']
                        if result == 'H':
                            result = 'A'
                        elif result == 'A':
                            result = 'H'
                    else:
                        result = m['FTResult']
                    
                    if result == 'A':
                        points.append(3)
                    elif result == 'D':
                        points.append(1)
                    else:
                        points.append(0)
                
                df.loc[idx, 'Form5Away'] = sum(points)
                
                streak = 0
                for _, m in prev.iloc[::-1].iterrows():
                    won = m['FTResult'] == 'A' if m['IsHome'] == 0 else m['FTResult'] == 'H'
                    if won:
                        streak += 1
                    else:
                        break
                df.loc[idx, 'WinStreak_Away'] = streak
                
                if len(prev) >= 3:
                    wins = sum(1 for _, m in prev.tail(3).iterrows()
                              if (m['IsHome'] == 0 and m['FTResult'] == 'A') or
                                 (m['IsHome'] == 1 and m['FTResult'] == 'H'))
                    df.loc[idx, 'AwayWinRate'] = wins / 3
    
    return df

def calculate_rest_days(df):
    """Calculate days since last match"""
    df = df.sort_values('Date').copy()
    df['RestDaysHome'] = np.nan
    df['RestDaysAway'] = np.nan
    
    all_teams_list = np.unique(df[['Home', 'Away']].values)
    
    for team in all_teams_list:
        team_matches = df[(df['Home'] == team) | (df['Away'] == team)].copy()
        
        for i in range(1, len(team_matches)):
            current = team_matches.iloc[i]
            prev = team_matches.iloc[i-1]
            rest_days = (current['Date'] - prev['Date']).days
            
            idx = current.name
            if current['Home'] == team:
                df.loc[idx, 'RestDaysHome'] = rest_days
            else:
                df.loc[idx, 'RestDaysAway'] = rest_days
    
    return df

# ==================== MAIN EXECUTION ====================
print("\n🚀 Starting Big 5 Leagues weekly scraper...\n")

driver = webdriver.Chrome(options=options)
all_leagues_data = []

try:
    for league_name, league_config in LEAGUES.items():
        league_matches = scrape_league(league_name, league_config, driver)
        
        if league_matches:
            league_df = process_league_data(league_matches, league_name)
            
            if not league_df.empty:
                league_df = add_elo_and_encode(league_df)
                all_leagues_data.append(league_df)
                
                checkpoint_file = f"checkpoint_{league_name.replace(' ', '_').lower()}_weekly.csv"
                league_df.to_csv(checkpoint_file, index=False)
                print(f"✓ Saved checkpoint: {checkpoint_file}")
        
        print(f"\n⏳ Waiting before next league...")
        time.sleep(random.uniform(15, 30))

finally:
    driver.quit()
    print("\n✓ Browser closed")

if not all_leagues_data:
    print("\n⚠️ No new matches scraped from any league this week.")
    exit()

# ==================== COMBINE NEW DATA ====================
print("\n" + "=" * 70)
print("COMBINING NEW MATCHES")
print("=" * 70)

new_matches_df = pd.concat(all_leagues_data, ignore_index=True)
print(f"\n✓ Combined {len(all_leagues_data)} leagues")
print(f"✓ New matches this week: {len(new_matches_df)}")

# ==================== MERGE WITH EXISTING DATA ====================
print("\n📊 Checking for existing data to merge with...")

if os.path.exists(OUTPUT_FILE):
    print(f"✓ Found existing file: {OUTPUT_FILE}")
    existing_df = pd.read_csv(OUTPUT_FILE)
    existing_df['Date'] = pd.to_datetime(existing_df['Date'])
    print(f"  Existing records: {len(existing_df)}")
    print(f"  Latest match: {existing_df['Date'].max()}")
    
    # Define base columns
    base_columns = [
        'Date', 'League', 'Home', 'Away', 'FTResult',
        'HomeElo', 'AwayElo', 'home_encoded', 'away_encoded',
        'HomeShots', 'AwayShots', 'HomeTarget', 'AwayTarget'
    ]
    
    optional_columns = ['FTHG', 'FTAG']
    for col in optional_columns:
        if col in new_matches_df.columns:
            base_columns.append(col)
    
    # Find common columns
    existing_cols = [col for col in base_columns if col in existing_df.columns]
    new_cols = [col for col in base_columns if col in new_matches_df.columns]
    common_columns = list(set(existing_cols) & set(new_cols))
    
    print(f"  Merging on common columns: {common_columns}")
    
    existing_base = existing_df[common_columns].copy()
    new_base = new_matches_df[common_columns].copy()
    
    combined_df = pd.concat([existing_base, new_base], ignore_index=True)
    combined_df = combined_df.drop_duplicates(subset=['Date', 'League', 'Home', 'Away'], keep='last')
    combined_df = combined_df.sort_values('Date').reset_index(drop=True)
    
    matches_df = combined_df
    print(f"✓ Total dataset after merge: {len(matches_df)} matches")
else:
    print("⚠️ No existing file found. This will be the initial dataset.")
    matches_df = new_matches_df

# ==================== CALCULATE FEATURES ON FULL DATASET ====================
print("\n📈 Calculating form features on FULL dataset...")
matches_df = calculate_form(matches_df)
print("✓ Calculated form features using full historical data")

print("\n😴 Calculating rest days on FULL dataset...")
matches_df = calculate_rest_days(matches_df)
print("✓ Calculated rest days using full historical data")

# ==================== FINAL DATASET ====================
print("\n✅ Preparing final dataset...")

final_features = [
    'Date', 'League', 'Home', 'Away',
    'HomeElo', 'AwayElo', 'Form5Home', 'Form5Away', 'FTResult',
    'home_encoded', 'away_encoded', 'WinStreak_Home', 'WinStreak_Away',
    'HomeWinRate', 'AwayWinRate', 'RestDaysHome', 'RestDaysAway',
    'HomeShots', 'AwayShots', 'HomeTarget', 'AwayTarget'
]

final_df = matches_df[final_features].copy()

print(f"✓ Final dataset prepared: {len(final_df)} matches")
print(f"  Matches with results: {final_df['FTResult'].notna().sum()}")

# Display summary by league
print("\n📊 Matches by League:")
for league in final_df['League'].unique():
    league_data = final_df[final_df['League'] == league]
    print(f"   {league}: {len(league_data)} matches")

# ==================== SAVE ====================
print(f"\n💾 Saving to {OUTPUT_FILE}...")
final_df.to_csv(OUTPUT_FILE, index=False)

print("\n" + "=" * 70)
print("✅ WEEKLY SCRAPING COMPLETE!")
print("=" * 70)
print(f"Output file: {OUTPUT_FILE}")
print(f"Total matches: {len(final_df)}")
print(f"Date range: {final_df['Date'].min()} to {final_df['Date'].max()}")
print(f"\nNew matches added this week: {len(new_matches_df)}")
print("\n🎯 Ready for prediction model!")