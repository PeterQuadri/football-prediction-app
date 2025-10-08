from flask import Flask, render_template, request, jsonify
import pandas as pd
import numpy as np
import pickle
import logging
import os
from datetime import datetime
import json

# Import the feature compiler
from feature_compiler import FeatureCompiler

app = Flask(__name__)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize feature compiler and model
try:
    feature_compiler = FeatureCompiler(
        csv_path=r'D:\DOCUMENTS\RAIN\AIML\First_semester\Project\fbproject\big5_leagues_2025_26_features.csv',
        historical_csv_path=r'D:\DOCUMENTS\RAIN\AIML\First_semester\Project\fbproject\merged_matches.csv.gz'
    )
    
    # Load the trained model
    with open('models/football_predictor.pkl', 'rb') as f:
        model = pickle.load(f)
    
    # Load result encoder
    with open('models/result_encoder.pkl', 'rb') as f:
        result_encoder = pickle.load(f)
    
    logger.info("Model and feature compiler initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize: {str(e)}")
    feature_compiler = None
    model = None
    result_encoder = None


@app.route('/')
def index():
    """Serve the main page"""

    status_file = "status.json"
    if os.path.exists(status_file):
        with open(status_file, "r") as f:
            status = json.load(f)
    else:
        status = {
            "last_data_update": "Not available",
            "last_model_update": "Not available"
        }

    return render_template("index.html", status=status)

@app.route('/predict', methods=['POST'])
def predict():
    """Handle prediction requests"""
    try:
        # Check if services are available
        if feature_compiler is None or model is None:
            return jsonify({'error': 'Prediction service unavailable'}), 503
        
        # Validate request
        if not request.is_json:
            return jsonify({'error': 'Request must be JSON'}), 400
        
        data = request.get_json()
        
        if not data or 'home_team' not in data or 'away_team' not in data:
            return jsonify({'error': 'Missing home_team or away_team'}), 400
        
        home_team = data['home_team'].strip()
        away_team = data['away_team'].strip()
        
        if not home_team or not away_team:
            return jsonify({'error': 'Team names cannot be empty'}), 400
        
        if len(home_team) > 50 or len(away_team) > 50:
            return jsonify({'error': 'Team names too long'}), 400
        
        if home_team.lower() == away_team.lower():
            return jsonify({'error': 'Teams cannot be the same'}), 400
        
        logger.info(f"Processing prediction request: {home_team} vs {away_team}")
        
        # Compile features
        try:
            features = feature_compiler.compile_features(home_team, away_team)
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        
        # Prepare features for prediction (in correct order)
        feature_order = ['HomeElo', 'AwayElo', 'Form5Home', 'Form5Away', 
                        'home_encoded', 'away_encoded', 'AwayWinRate3', 
                        'HomeShots3', 'AwayShots3', 'AwayTarget3']
        
        feature_array = np.array([[features[col] for col in feature_order]])
        
        # Make prediction
        prediction_encoded = model.predict(feature_array)[0]
        probabilities = model.predict_proba(feature_array)[0]
        
        # Decode prediction
        prediction_label = result_encoder.inverse_transform([prediction_encoded])[0]
        
        # Map to readable format
        outcome_map = {'A': 'Away Win', 'D': 'Draw', 'H': 'Home Win'}
        prediction_text = outcome_map.get(prediction_label, prediction_label)
        
        # Format probabilities
        prob_dict = {
            'Home Win': float(probabilities[result_encoder.transform(['H'])[0]]),
            'Draw': float(probabilities[result_encoder.transform(['D'])[0]]),
            'Away Win': float(probabilities[result_encoder.transform(['A'])[0]])
        }
        
        # Format features for display (rounded and readable)
        display_features = {
            'Home Elo': round(features['HomeElo'], 2),
            'Away Elo': round(features['AwayElo'], 2),
            'Home Form (5 games)': round(features['Form5Home'], 1),
            'Away Form (5 games)': round(features['Form5Away'], 1),
            'Away Win Rate (3 games)': f"{round(features['AwayWinRate3'] * 100, 1)}%",
            'Home Avg Shots (3 games)': round(features['HomeShots3'], 1),
            'Away Avg Shots (3 games)': round(features['AwayShots3'], 1),
            'Away Avg Shots on Target (3 games)': round(features['AwayTarget3'], 1)
        }
        
        response_data = {
            'prediction': prediction_text,
            'probabilities': prob_dict,
            'features_used': display_features,
            'teams': {
                'home': home_team,
                'away': away_team
            }
        }
        
        logger.info(f"Prediction successful: {prediction_text}")
        return jsonify(response_data)
        
    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/historical', methods=['POST'])
def historical():
    """Handle historical match requests"""
    try:
        # --- Service check ---
        if feature_compiler is None:
            return jsonify({'error': 'Historical match service unavailable'}), 503

        # --- Validate request type ---
        if not request.is_json:
            return jsonify({'error': 'Request must be JSON'}), 400

        data = request.get_json()

        # --- Validate required fields ---
        if not data or 'home_team' not in data or 'away_team' not in data:
            return jsonify({'error': 'Missing home_team or away_team'}), 400

        home_team = data['home_team'].strip()
        away_team = data['away_team'].strip()
        start_date = data.get('start_date')
        end_date = data.get('end_date')

        if not home_team or not away_team:
            return jsonify({'error': 'Team names cannot be empty'}), 400

        logger.info(f"Processing historical request: {home_team} vs {away_team}")

        # --- Fetch historical matches ---
        try:
            matches = feature_compiler.get_historical_match(
                home_team, away_team, start_date, end_date
            )
        except Exception as e:
            return jsonify({'error': f'Error retrieving historical data: {str(e)}'}), 500

        if not matches:
            return jsonify({
                'message': f'No historical matches found between {home_team} and {away_team}',
                'matches': []
            })

        # --- Clean and format match data ---
        for match in matches:
            # Format date
            if 'MatchDate' in match:
                match['MatchDate'] = pd.to_datetime(match['MatchDate']).strftime('%Y-%m-%d')

            # Replace NaN and inf values with None for JSON compatibility
            for key, value in match.items():
                if pd.isna(value):
                    match[key] = "N/A"
                elif isinstance(value, float) and np.isinf(value):
                    match[key] = None

        # --- Prepare response ---
        response_data = {
            'message': f'Found {len(matches)} historical match(es)',
            'matches': matches,
            'teams': {
                'home': home_team,
                'away': away_team
            }
        }

        logger.info(f"Historical search successful: {len(matches)} matches found")
        return jsonify(response_data)

    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Historical search error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'model_loaded': model is not None,
        'feature_compiler_loaded': feature_compiler is not None
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug_mode = os.environ.get('FLASK_ENV') == 'development'
    app.run(host='0.0.0.0', port=port, debug=debug_mode)
