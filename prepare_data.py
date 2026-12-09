"""
prepare_data.py
Builds data/foods.csv (one row per food, nutrients per 100 g)
from the USDA SR Legacy CSV files placed in data/raw/.

Run:  python prepare_data.py
"""
from pathlib import Path
import pandas as pd

RAW = Path("data/raw")
OUT = Path("data/foods.csv")

PER_CATEGORY = 60          # max foods kept from each food group
SKIP_CATEGORIES = ["Baby Foods", "American Indian/Alaska Native Foods"]

# nutrient_id in USDA files -> our column name
NUTRIENTS = {1008: "kcal", 1003: "protein", 1004: "fat",
             1005: "carbs", 1079: "fiber", 2000: "sugar"}


def read(name, **kw):
    path = RAW / name
    if not path.exists():
        raise SystemExit(f"Missing file: {path}\nCopy it from the unzipped USDA folder into data/raw/")
    return pd.read_csv(path, **kw)


# 1) read the files (only the columns we need)
food = read("food.csv", usecols=["fdc_id", "description", "food_category_id"],
            dtype={"food_category_id": str})
fn = read("food_nutrient.csv", usecols=["fdc_id", "nutrient_id", "amount"])
nut = read("nutrient.csv")
cat = read("food_category.csv", dtype=str)
print("food.csv rows:", len(food))

# 2) check: print the USDA names of the nutrient ids we use
print("\nNutrients used (check that the names match):")
print(nut[nut["id"].isin(NUTRIENTS)][["id", "name", "unit_name"]].to_string(index=False))

# 3) one row per food, one column per nutrient
fn = fn[fn["nutrient_id"].isin(NUTRIENTS)]
table = fn.pivot_table(index="fdc_id", columns="nutrient_id", values="amount", aggfunc="first")
table = table.rename(columns=NUTRIENTS).reset_index()
for col in NUTRIENTS.values():
    if col not in table:
        table[col] = float("nan")

# foods without the four main values are dropped; fiber and sugar default to 0
table = table.dropna(subset=["kcal", "protein", "fat", "carbs"])
table[["fiber", "sugar"]] = table[["fiber", "sugar"]].fillna(0)

# 4) add names and food groups
df = food.merge(table, on="fdc_id", how="inner")
df = df.rename(columns={"description": "name"})

cat = cat.rename(columns={"description": "category"})
merged = df.merge(cat[["id", "category"]], left_on="food_category_id", right_on="id", how="left")
if merged["category"].isna().mean() > 0.2:          # maybe the file uses the code column instead
    cat["code4"] = cat["code"].str.zfill(4)
    df["code4"] = df["food_category_id"].str.zfill(4)
    merged = df.merge(cat[["code4", "category"]], on="code4", how="left")
if merged["category"].isna().mean() > 0.2:
    print("WARNING: food groups could not be matched. Send a screenshot of food_category.csv.")
df = merged
df["category"] = df["category"].fillna("Other")
df = df[~df["category"].isin(SKIP_CATEGORIES)]

# 5) keep the most "general" foods of each group:
#    fewer commas and shorter names usually mean a common food (e.g. "Apples, raw")
df["commas"] = df["name"].str.count(",")
df["length"] = df["name"].str.len()
df = df.sort_values(["category", "commas", "length"])
df = df.groupby("category").head(PER_CATEGORY)

# 6) save
cols = ["fdc_id", "name", "category", "kcal", "protein", "fat", "carbs", "fiber", "sugar"]
df = df[cols].round(1).sort_values(["category", "name"]).reset_index(drop=True)
OUT.parent.mkdir(exist_ok=True)
df.to_csv(OUT, index=False)

print(f"\nSaved {len(df)} foods to {OUT}")
print(df["category"].value_counts().to_string())
print()
print(df.head(5).to_string())
