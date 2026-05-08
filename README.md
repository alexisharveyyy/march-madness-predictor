# March Madness Head-to-Head Predictor

Author: Alexis Harvey

A machine learning model used to predict NCAA tournament matchup outcomes using **only current 2025-26 season statistics**. No historical tournament data is used — the model learns purely from this season's team performance profiles and makes projections based on that data. 

## Quick Start

```bash
chmod +x run.sh
./run.sh
```

This will: scrape data, train the model, start the API, and launch the frontend.

## Manual Setup

### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 2. Scrape data & build features

```bash
cd src && python data_pipeline.py
```

### 3. Train the model

```bash
cd src && python model.py
```

### 4. Start the API server

```bash
cd src && python api.py
# Runs on http://localhost:5050
```

### 5. Start the frontend (separate terminal)

```bash
cd frontend
npm install
npm run dev
# Opens on http://localhost:5173
```

## Project Structure

```
├── data/                  # Scraped data (generated)
├── src/
│   ├── data_pipeline.py   # Scraping + feature engineering
│   ├── model.py           # Model training + evaluation
│   ├── api.py             # Flask prediction API
│   └── utils.py           # Shared constants + helpers
├── models/                # Saved model artifacts (generated)
├── outputs/               # Figures and comparison results
├── frontend/              # React + Vite + Tailwind app
└── run.sh                 # One-command launcher
```

## How It Works

1. **Data**: Scrapes team stats from Sports Reference (basic + advanced metrics)
2. **Features**: For each matchup, computes stat deltas between the two teams
3. **Model**: Trains Logistic Regression, Random Forest, and XGBoost; selects best by log loss
4. **API**: Flask server computes predictions on demand
5. **Frontend**: React app with team search, stat cards, and probability visualization

## API Endpoints

- `GET /api/teams` — list all teams
- `GET /api/team/<name>` — team stat profile
- `POST /api/predict` — `{"team_a": "Duke", "team_b": "UNC"}` → win probabilities
