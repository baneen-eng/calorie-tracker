"""Week 5: accounts, profile, daily calorie target and meal log."""
import os
import secrets
from datetime import date
from functools import wraps
from pathlib import Path

import pandas as pd
from flask import (Flask, flash, redirect, render_template, request, session, url_for, abort)
from werkzeug.security import check_password_hash, generate_password_hash

import db
from recommender import FoodRecommender
from nutrition import ACTIVITY, GOALS, MEAL_TYPES, daily_target, scale
from validators import check_profile

app = Flask(__name__)

# secret key: created once and saved in instance/secret.key (never uploaded to GitHub)
key_file = Path("instance/secret.key")
key_file.parent.mkdir(exist_ok=True)
if not key_file.exists():
    key_file.write_text(secrets.token_hex(32))
app.secret_key = key_file.read_text()

db.init_db()
foods = pd.read_csv("data/foods.csv")
foods_by_id = {int(r["fdc_id"]): r for r in foods.to_dict("records")}
recommender = FoodRecommender(foods)


# ---------- helpers ----------
def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def current_user():
    if "user_id" not in session:
        return None
    return db.query("SELECT * FROM users WHERE id = ?", (session["user_id"],), one=True)


def profile_complete(user):
    return all(user[k] is not None for k in ("sex", "age", "height_cm", "weight_kg", "activity", "goal"))


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


@app.before_request
def check_csrf():
    if request.method == "POST":
        sent = request.form.get("csrf")
        if not sent or sent != session.get("csrf"):
            abort(400, "Invalid form token. Go back, refresh the page and try again.")


@app.context_processor
def inject():
    return {"csrf_token": csrf_token, "user": current_user()}


# ---------- accounts ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not (3 <= len(username) <= 20) or not username.isalnum():
            flash("Username: 3 to 20 letters or digits only.", "danger")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
        elif db.query("SELECT id FROM users WHERE username = ?", (username,), one=True):
            flash("This username is already taken.", "danger")
        else:
            uid = db.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                             (username, generate_password_hash(password)))
            session.clear()
            session["user_id"] = uid
            flash("Account created. Please complete your profile.", "success")
            return redirect(url_for("profile"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        row = db.query("SELECT * FROM users WHERE username = ?",
                       (request.form.get("username", "").strip(),), one=True)
        if row and check_password_hash(row["password_hash"], request.form.get("password", "")):
            session.clear()
            session["user_id"] = row["id"]
            return redirect(url_for("dashboard"))
        flash("Wrong username or password.", "danger")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        try:
            sex = request.form["sex"]
            age = int(request.form["age"])
            height = float(request.form["height_cm"])
            weight = float(request.form["weight_kg"])
            activity = request.form["activity"]
            goal = request.form["goal"]
        except (KeyError, ValueError):
            flash("Please fill all fields with valid numbers.", "danger")
            return redirect(url_for("profile"))
        if sex not in ("male", "female") or activity not in ACTIVITY or goal not in GOALS:
            abort(400)
        errors = check_profile(age, height, weight)
        if errors:
            for message in errors:
                flash(message, "danger")
            return redirect(url_for("profile"))
        db.execute("""UPDATE users SET sex=?, age=?, height_cm=?, weight_kg=?, activity=?, goal=?
                      WHERE id=?""", (sex, age, height, weight, activity, goal, session["user_id"]))
        flash("Profile saved.", "success")
        return redirect(url_for("dashboard"))
    return render_template("profile.html", activity=ACTIVITY, goals=GOALS)


# ---------- foods and meals ----------
@app.route("/foods")
@login_required
def food_list():
    q = request.args.get("q", "").strip()
    cat = request.args.get("cat", "")
    result = foods
    if q:
        result = result[result["name"].str.contains(q, case=False, na=False, regex=False)]
    if cat:
        result = result[result["category"] == cat]
    return render_template("foods.html", foods=result.head(100).to_dict("records"),
                           q=q, cat=cat, categories=sorted(foods["category"].unique()),
                           total=len(result), meal_types=MEAL_TYPES)


@app.route("/meals/add", methods=["POST"])
@login_required
def add_meal():
    try:
        fdc_id = int(request.form["fdc_id"])
        grams = float(request.form["grams"])
    except (KeyError, ValueError):
        flash("Enter the amount in grams as a number.", "danger")
        return redirect(url_for("food_list"))
    meal_type = request.form.get("meal_type")
    if fdc_id not in foods_by_id or meal_type not in MEAL_TYPES or not (0 < grams <= 5000):
        flash("Invalid food, meal type or amount (1 to 5000 g).", "danger")
        return redirect(url_for("food_list"))
    food = foods_by_id[fdc_id]
    n = scale(food, grams)
    db.execute("""INSERT INTO meals (user_id, fdc_id, food_name, meal_type, grams, kcal, protein, fat, carbs, eaten_on)
                  VALUES (?,?,?,?,?,?,?,?,?,?)""",
               (session["user_id"], fdc_id, food["name"], meal_type, grams,
                n["kcal"], n["protein"], n["fat"], n["carbs"], date.today().isoformat()))
    flash(f"Added {food['name']} ({grams:g} g).", "success")
    return redirect(url_for("dashboard"))


@app.route("/meals/<int:meal_id>/delete", methods=["POST"])
@login_required
def delete_meal(meal_id):
    db.execute("DELETE FROM meals WHERE id = ? AND user_id = ?", (meal_id, session["user_id"]))
    return redirect(url_for("dashboard"))


@app.route("/food/<int:fdc_id>")
@login_required
def food_detail(fdc_id):
    if fdc_id not in foods_by_id:
        abort(404)
    u = current_user()
    goal = u["goal"] or "maintain"
    return render_template("food_detail.html", food=foods_by_id[fdc_id], goal=goal,
                           goals=GOALS, meal_types=MEAL_TYPES,
                           similar=recommender.similar(fdc_id),
                           alternatives=recommender.alternatives(fdc_id, goal))


@app.route("/recommend")
@login_required
def recommend():
    u = current_user()
    rows = db.query("SELECT DISTINCT fdc_id FROM meals WHERE user_id = ?", (u["id"],))
    eaten_ids = [r["fdc_id"] for r in rows]
    suggestions = recommender.for_user(eaten_ids, u["goal"] or "maintain")
    return render_template("recommend.html", suggestions=suggestions, count=len(eaten_ids),
                           goals=GOALS, goal=u["goal"] or "maintain", meal_types=MEAL_TYPES)


@app.route("/")
@login_required
def dashboard():
    u = current_user()
    if not profile_complete(u):
        flash("Please complete your profile first.", "warning")
        return redirect(url_for("profile"))
    today = date.today().isoformat()
    meals = db.query("SELECT * FROM meals WHERE user_id = ? AND eaten_on = ? ORDER BY id",
                     (u["id"], today))
    eaten = round(sum(m["kcal"] for m in meals), 1)
    target = daily_target(u)
    totals = {n: round(sum(m[n] for m in meals), 1) for n in ("protein", "fat", "carbs")}
    return render_template("dashboard.html", meals=meals, eaten=eaten, target=target,
                           remaining=round(target - eaten, 1), totals=totals,
                           percent=min(100, round(eaten / target * 100)), meal_types=MEAL_TYPES)


if __name__ == "__main__":
    app.run(debug=True)
