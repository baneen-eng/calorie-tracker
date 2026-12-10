"""
Content-based food recommender.

Every food is described by its own content ("features"):
  1) nutrients per 100 g (kcal, protein, fat, carbs, fiber, sugar)  -> scaled to 0..1
  2) words in its name (TF-IDF)
  3) its food group (one-hot)
Two foods are similar when their feature vectors point in the same direction
(cosine similarity).
"""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder

NUTRIENT_COLS = ["kcal", "protein", "fat", "carbs", "fiber", "sugar"]

# how much each block counts (change these in the weekly task)
W_NUTRIENTS = 1.0
W_NAME = 0.6
W_GROUP = 0.8


class FoodRecommender:
    def __init__(self, foods: pd.DataFrame):
        self.foods = foods.reset_index(drop=True)
        self.index_of = {int(f): i for i, f in enumerate(self.foods["fdc_id"])}

        nutrients = MinMaxScaler().fit_transform(self.foods[NUTRIENT_COLS])
        words = TfidfVectorizer(stop_words="english", token_pattern=r"[A-Za-z]{3,}").fit_transform(
            self.foods["name"]).toarray()
        groups = OneHotEncoder().fit_transform(self.foods[["category"]]).toarray()

        self.features = np.hstack([W_NUTRIENTS * nutrients, W_NAME * words, W_GROUP * groups])
        self.similarity = cosine_similarity(self.features)      # foods x foods

    # ---- 1) foods similar to one food ----
    def similar(self, fdc_id, n=6):
        i = self.index_of[int(fdc_id)]
        order = np.argsort(-self.similarity[i])
        rows = [j for j in order if j != i][:n]
        return self._result(rows, self.similarity[i])

    # ---- 2) lighter / richer alternatives to one food, depending on the goal ----
    def alternatives(self, fdc_id, goal, n=5):
        i = self.index_of[int(fdc_id)]
        base = self.foods.iloc[i]
        order = [j for j in np.argsort(-self.similarity[i]) if j != i][:40]
        keep = []
        for j in order:
            f = self.foods.iloc[j]
            if goal == "lose" and f["kcal"] < base["kcal"]:
                keep.append(j)
            elif goal == "gain" and f["kcal"] > base["kcal"] and f["protein"] >= base["protein"]:
                keep.append(j)
            elif goal == "maintain":
                keep.append(j)
        return self._result(keep[:n], self.similarity[i])

    # ---- 3) suggestions for a user, from the foods he/she ate ----
    def for_user(self, eaten_ids, goal, n=8):
        ids = [self.index_of[int(x)] for x in eaten_ids if int(x) in self.index_of]
        if not ids:
            return self._result([], None)
        profile = self.features[ids].mean(axis=0, keepdims=True)    # the user's taste vector
        score = cosine_similarity(profile, self.features)[0]
        rows = []
        for j in np.argsort(-score):
            f = self.foods.iloc[j]
            if j in ids:
                continue
            if goal == "lose" and f["kcal"] > 200:
                continue
            if goal == "gain" and f["protein"] < 8:
                continue
            rows.append(j)
            if len(rows) == n:
                break
        return self._result(rows, score)

    def _result(self, rows, scores):
        out = []
        for j in rows:
            r = self.foods.iloc[j].to_dict()
            r["match"] = round(float(scores[j]) * 100)
            out.append(r)
        return out
