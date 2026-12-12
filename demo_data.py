"""
Adds sample meals for the last 7 days to ONE user, so the charts have something to show.
For screenshots and testing only.

  python demo_data.py baneen1          add sample meals
  python demo_data.py baneen1 clear    delete ALL meals of that user
"""
import random
import sys
from datetime import date, timedelta

import pandas as pd

import db
from nutrition import MEAL_TYPES, scale

if len(sys.argv) < 2:
    raise SystemExit("Usage: python demo_data.py <username> [clear]")
user = db.query("SELECT id FROM users WHERE username = ?", (sys.argv[1],), one=True)
if user is None:
    raise SystemExit("No such user. Register in the website first.")

if len(sys.argv) > 2 and sys.argv[2] == "clear":
    db.execute("DELETE FROM meals WHERE user_id = ?", (user["id"],))
    raise SystemExit("All meals of this user were deleted.")

foods = pd.read_csv("data/foods.csv").to_dict("records")
random.seed(1)
for back in range(1, 7):                                  # yesterday ... 6 days ago
    day = (date.today() - timedelta(days=back)).isoformat()
    for _ in range(random.randint(4, 7)):
        f = random.choice(foods)
        grams = random.choice([50, 100, 150, 200])
        n = scale(f, grams)
        db.execute("""INSERT INTO meals (user_id, fdc_id, food_name, meal_type, grams, kcal, protein, fat, carbs, eaten_on)
                      VALUES (?,?,?,?,?,?,?,?,?,?)""",
                   (user["id"], f["fdc_id"], f["name"], random.choice(MEAL_TYPES), grams,
                    n["kcal"], n["protein"], n["fat"], n["carbs"], day))
print("Sample meals added for the last 6 days.")
