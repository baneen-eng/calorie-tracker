"""Calorie calculations (Mifflin-St Jeor equation)."""

ACTIVITY = {
    "sedentary": ("Sedentary (little or no exercise)", 1.2),
    "light": ("Light (exercise 1-3 days a week)", 1.375),
    "moderate": ("Moderate (exercise 3-5 days a week)", 1.55),
    "active": ("Active (exercise 6-7 days a week)", 1.725),
    "very_active": ("Very active (hard exercise or physical job)", 1.9),
}
GOALS = {"lose": "Lose weight", "maintain": "Maintain weight", "gain": "Gain weight"}
MEAL_TYPES = ["breakfast", "lunch", "dinner", "snack"]


def bmr(sex, weight_kg, height_cm, age):
    """Basal metabolic rate in kcal/day."""
    s = 5 if sex == "male" else -161
    return 10 * weight_kg + 6.25 * height_cm - 5 * age + s


def daily_target(user):
    """Daily calorie target from a user row (needs sex, age, height, weight, activity, goal)."""
    tdee = bmr(user["sex"], user["weight_kg"], user["height_cm"], user["age"]) * ACTIVITY[user["activity"]][1]
    adjust = {"lose": -500, "maintain": 0, "gain": 300}[user["goal"]]
    return round(max(tdee + adjust, 1200))


def scale(food, grams):
    """Nutrients of `grams` grams of a food (the table values are per 100 g)."""
    k = grams / 100
    return {n: round(food[n] * k, 1) for n in ("kcal", "protein", "fat", "carbs")}
