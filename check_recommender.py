"""Quick check of the recommender, without the website.  Run: python check_recommender.py"""
import pandas as pd
from recommender import FoodRecommender

foods = pd.read_csv("data/foods.csv")
rec = FoodRecommender(foods)

for word in ["Apples", "Rice", "Chicken"]:
    match = foods[foods["name"].str.contains(word, case=False)]
    if match.empty:
        continue
    row = match.iloc[0]
    print(f"\nFoods similar to: {row['name']} ({row['kcal']} kcal)")
    for r in rec.similar(row["fdc_id"], n=5):
        print(f"  {r['match']:>3}%  {r['name']}  ({r['kcal']} kcal)  [{r['category']}]")
