import pandas as pd
import numpy as np
import pickle
import gzip
from datetime import datetime

class FeatureCompiler:
    def __init__(self, csv_path='big5_leagues_2025_26_features.csv', 
                 historical_csv_path='merged_matches.csv.gz'):
        """Initialize the feature compiler with CSV data and encoders."""
        self.csv_path = csv_path
        self.historical_csv_path = historical_csv_path
        
        # Load encoders
        with open('models/team_encoder.pkl', 'rb') as f:
            self.team_encoder = pickle.load(f)
        
        with open('models/team_name_map.pkl', 'rb') as f:
            self.name_map = pickle.load(f)
        
        # COMPREHENSIVE reverse mapping for encoding
        # Maps display names (from scraped data) -> historical encoded names (from training data)
        self.reverse_map = {
            # Premier League
            "Manchester United": "Man United",
            "Manchester City": "Man City",
            "Brighton and Hove Albion": "Brighton",
            "Brighton": "Brighton",  # Also accept Brighton directly
            "Newcastle United": "Newcastle",
            "West Ham United": "West Ham",
            "Leeds United": "Leeds",
            "Tottenham Hotspur": "Tottenham",
            "Wolverhampton Wanderers": "Wolves",
            "Nottingham Forest": "Nottm Forest",
            "Nott'ham Forest": "Nottm Forest",
            "Leicester City": "Leicester",
            "Ipswich Town": "Ipswich",
            
            # Bundesliga
            "Borussia Monchengladbach": "MGladbach",
            "Monchengladbach": "MGladbach",
            "Eintracht Frankfurt": "Ein Frankfurt",
            "FC Koln": "FC Koln",
            "Koln": "FC Koln",
            "Mainz 05": "Mainz",
            "Bayer Leverkusen": "Leverkusen",
            "Hamburger SV": "Hamburg",
            "St Pauli": "St Pauli",
            "St. Pauli": "St Pauli",
            "Fortuna Dusseldorf": "Fortuna Dusseldorf",
            "Munich 1860": "Munich 1860",
            "Greuther Furth": "Greuther Furth",
            "Holstein Kiel": "Holstein Kiel",
            
            # La Liga
            "Atletico Madrid": "Ath Madrid",
            "Athletic Bilbao": "Ath Bilbao",
            "Real Betis": "Betis",
            "Real Sociedad": "Sociedad",
            "Celta Vigo": "Celta",
            "Rayo Vallecano": "Vallecano",
            "Espanyol": "Espanol",
            "Deportivo Alaves": "Alaves",
            "Cadiz CF": "Cadiz",
            "Getafe CF": "Getafe",
            "Sporting Gijon": "Sp Gijon",
            "Racing Santander": "Santander",
            "Deportivo La Coruna": "La Coruna",
            
            # Serie A
            "Inter Milan": "Inter",
            "Internazionale": "Inter",
            "Hellas Verona": "Verona",
            "AC Milan": "Milan",
            "Atalanta BC": "Atalanta",
            "US Salernitana": "Salernitana",
            "Spezia Calcio": "Spezia",
            
            # Ligue 1
            "Paris Saint-Germain": "Paris SG",
            "Paris Saint Germain": "Paris SG",
            "Paris S-G": "Paris SG",
            "Saint-Etienne": "St Etienne",
            "Paris FC": "Paris FC",
            "Evian Thonon Gaillard": "Evian Thonon Gaillard",
            "AC Ajaccio": "Ajaccio",
        }
        
        # Load current season data
        self.df = pd.read_csv(csv_path)
        self.df['Date'] = pd.to_datetime(self.df['Date'], format='%d/%m/%Y', errors='coerce')
        
        print(f"✓ Feature compiler initialized")
        print(f"  Current season data: {len(self.df)} matches")
        print(f"  Leagues: {self.df['League'].unique().tolist() if 'League' in self.df.columns else 'N/A'}")
        print(f"  Teams in encoder: {len(self.team_encoder.classes_)}")
        
    def get_team_last_n_matches(self, team, n=3, exclude_current_date=None):
        """Get the last N matches for a team."""
        # Get all matches where team played
        home_matches = self.df[self.df['Home'] == team].copy()
        away_matches = self.df[self.df['Away'] == team].copy()
        
        print(f"  📊 Found {len(home_matches)} home + {len(away_matches)} away = {len(home_matches) + len(away_matches)} total matches for {team}")
        
        # Mark location
        home_matches['Location'] = 'Home'
        away_matches['Location'] = 'Away'
        
        # Combine and sort by date
        all_matches = pd.concat([home_matches, away_matches]).sort_values('Date', ascending=False)
        
        # Exclude current match if date provided
        if exclude_current_date:
            all_matches = all_matches[all_matches['Date'] < exclude_current_date]
            print(f"  ⏰ After date filter: {len(all_matches)} matches")
        
        result = all_matches.head(n)
        print(f"  ✓ Returning last {len(result)} matches")
        return result
    
    def calculate_form5(self, team, exclude_current_date=None):
        """Calculate Form5 (points from last 5 matches)."""
        matches = self.get_team_last_n_matches(team, n=5, exclude_current_date=exclude_current_date)
        
        if len(matches) == 0:
            return 0.0
        
        points = 0
        for _, match in matches.iterrows():
            if pd.isna(match['FTResult']):
                continue
                
            if match['Location'] == 'Home':
                if match['FTResult'] == 'H':
                    points += 3
                elif match['FTResult'] == 'D':
                    points += 1
            else:  # Away
                if match['FTResult'] == 'A':
                    points += 3
                elif match['FTResult'] == 'D':
                    points += 1
        
        return float(points)
    
    def calculate_rolling_avg(self, team, stat_col, location='Home', n=3, exclude_current_date=None):
        """Calculate rolling average for a specific statistic."""
        matches = self.get_team_last_n_matches(team, n=n, exclude_current_date=exclude_current_date)
    
        if len(matches) == 0:
            return 0.0
    
        values = []
        for _, match in matches.iterrows():
            # Determine which column to use based on where team played
            if match['Location'] == 'Home':
                # Team was home, use Home stats
                col_name = stat_col.replace('Away', 'Home') if 'Away' in stat_col else stat_col
            else:
                # Team was away, use Away stats
                col_name = stat_col.replace('Home', 'Away') if 'Home' in stat_col else stat_col
        
            if col_name in match and not pd.isna(match[col_name]):
                values.append(match[col_name])
    
        return float(np.mean(values)) if values else 0.0
    
    def calculate_win_rate(self, team, n=3, exclude_current_date=None):
        """Calculate win rate from last N matches."""
        matches = self.get_team_last_n_matches(team, n=n, exclude_current_date=exclude_current_date)
        
        if len(matches) == 0:
            return 0.0
        
        wins = 0
        for _, match in matches.iterrows():
            if pd.isna(match['FTResult']):
                continue
                
            if match['Location'] == 'Home' and match['FTResult'] == 'H':
                wins += 1
            elif match['Location'] == 'Away' and match['FTResult'] == 'A':
                wins += 1
        
        return float(wins / len(matches))
    
    def get_latest_elo(self, team, location='Home'):
        """Get the most recent Elo rating for a team."""
        matches = self.get_team_last_n_matches(team, n=1)
        
        if len(matches) == 0:
            # Default Elo if no matches found
            return 1500.0
        
        match = matches.iloc[0]
        if match['Location'] == 'Home':
            return float(match['HomeElo']) if not pd.isna(match['HomeElo']) else 1500.0
        else:
            return float(match['AwayElo']) if not pd.isna(match['AwayElo']) else 1500.0
    
    def compile_features(self, home_team, away_team):
        """
        Compile all features needed for prediction.
        
        Returns:
            dict: Dictionary containing all features
        """
        # For encoding, convert to historical names
        home_encoded_name = self.reverse_map.get(home_team, home_team)
        away_encoded_name = self.reverse_map.get(away_team, away_team)
        
        # Check if teams exist in encoder (using historical names)
        try:
            home_encoded = int(self.team_encoder.transform([home_encoded_name])[0])
            away_encoded = int(self.team_encoder.transform([away_encoded_name])[0])
        except ValueError as e:
            # Try without mapping
            try:
                home_encoded = int(self.team_encoder.transform([home_team])[0])
                away_encoded = int(self.team_encoder.transform([away_team])[0])
            except ValueError:
                # Show available teams for debugging
                available = self.team_encoder.classes_.tolist()
                raise ValueError(
                    f"Unknown team(s). '{home_team}' (mapped to '{home_encoded_name}') or "
                    f"'{away_team}' (mapped to '{away_encoded_name}') not found in training data. "
                    f"Available teams: {', '.join(sorted(available)[:20])}..."
                )
        
        # Don't exclude by date - use ALL available matches for feature calculation
        # This allows us to use the most recent data available
        print(f"\n🔍 Compiling features for {home_team} vs {away_team}")
        
        # Compile features using original team names for CSV lookups
        features = {
            'HomeElo': self.get_latest_elo(home_team, 'Home'),
            'AwayElo': self.get_latest_elo(away_team, 'Away'),
            'Form5Home': self.calculate_form5(home_team, exclude_current_date=None),
            'Form5Away': self.calculate_form5(away_team, exclude_current_date=None),
            'home_encoded': home_encoded,
            'away_encoded': away_encoded,
            'AwayWinRate3': self.calculate_win_rate(away_team, n=3, exclude_current_date=None),
            'HomeShots3': self.calculate_rolling_avg(home_team, 'HomeShots', 'Home', n=3, exclude_current_date=None),
            'AwayShots3': self.calculate_rolling_avg(away_team, 'AwayShots', 'Away', n=3, exclude_current_date=None),
            'AwayTarget3': self.calculate_rolling_avg(away_team, 'AwayTarget', 'Away', n=3, exclude_current_date=None)
        }
        
        # Debug output
        print(f"✓ HomeElo: {features['HomeElo']:.2f}, AwayElo: {features['AwayElo']:.2f}")
        print(f"✓ Form5Home: {features['Form5Home']:.1f}, Form5Away: {features['Form5Away']:.1f}")
        print(f"✓ HomeShots3: {features['HomeShots3']:.1f}, AwayShots3: {features['AwayShots3']:.1f}")
        print(f"✓ AwayWinRate3: {features['AwayWinRate3']:.3f}, AwayTarget3: {features['AwayTarget3']:.1f}")
        
        return features
    
    def get_historical_match(self, home_team, away_team, start_date=None, end_date=None):
        """
        Retrieve historical match data.
        
        Args:
            home_team: Home team name
            away_team: Away team name
            start_date: Start date for search (optional)
            end_date: End date for search (optional)
            
        Returns:
            list: List of matching historical matches
        """
        # Load historical data from gzip
        with gzip.open(self.historical_csv_path, "rt") as f:
            hist_df = pd.read_csv(f, dtype={'MatchTime': str}, low_memory=False)
        
        hist_df['MatchDate'] = pd.to_datetime(hist_df['MatchDate'], errors='coerce')
        
        # Try to find matches with multiple name variations
        possible_home_names = [home_team, self.reverse_map.get(home_team, home_team)]
        possible_away_names = [away_team, self.reverse_map.get(away_team, away_team)]
        
        # Remove duplicates
        possible_home_names = list(set(possible_home_names))
        possible_away_names = list(set(possible_away_names))
        
        matches = pd.DataFrame()
        
        for h_name in possible_home_names:
            for a_name in possible_away_names:
                temp_matches = hist_df[
                    (hist_df['HomeTeam'] == h_name) & 
                    (hist_df['AwayTeam'] == a_name)
                ]
                if not temp_matches.empty:
                    matches = pd.concat([matches, temp_matches])
        
        # Remove duplicates
        matches = matches.drop_duplicates()
        
        # Filter by date range if provided
        if start_date:
            matches = matches[matches['MatchDate'] >= pd.to_datetime(start_date)]
        if end_date:
            matches = matches[matches['MatchDate'] <= pd.to_datetime(end_date)]
        
        # Sort by date descending
        matches = matches.sort_values('MatchDate', ascending=False)
        
        # Select relevant columns for display
        display_cols = [
            'MatchDate', 'HomeTeam', 'AwayTeam', 
            'FTHome', 'FTAway', 'FTResult',
            'HomeShots', 'AwayShots', 'HomeTarget', 'AwayTarget',
            'HomeCorners', 'AwayCorners', 'HomeFouls', 'AwayFouls',
            'HomeYellow', 'AwayYellow', 'HomeRed', 'AwayRed'
        ]
        
        # Only include columns that exist
        available_cols = [col for col in display_cols if col in matches.columns]
        
        return matches[available_cols].to_dict('records')