Calorie Tracker and Diet Recommender

This web application tracks daily calories and nutrients from meal logs based on USDA food composition data. It also recommends similar foods, goal-based alternatives, and personalized meal suggestions.

Run steps:
cd Desktop\calorie-tracker
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py prepare_data.py
py app.py

Copy the four USDA files into data/raw; the four USDA files in data/raw are not uploaded to GitHub.

