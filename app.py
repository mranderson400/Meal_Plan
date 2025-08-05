from flask import Flask, request, render_template, redirect
import pandas as pd

from meal_planner import get_meal_recommendation, store_recommendation_to_db, get_meal_recommendation_from_db

app = Flask(__name__)

@app.route("/")
def welcome():
    return render_template("welcome.html")


@app.route("/recipes")
def view_recipes():
    # Fetch recipes from the database
    recipes_df = get_meal_recommendation_from_db()
    recipes = recipes_df.to_dict(orient="records")
    return render_template("recipes.html", recipes=recipes)

@app.route("/recommend", methods=["POST"])
def recommend():
    calorie_requirement = int(request.form["calories"])
    diet = request.form.get("diet")  # Get diet preference
    cuisine_type = request.form.get("cuisineType")  # Get cuisine type
    
    meals = get_meal_recommendation(calorie_requirement, diet, cuisine_type)
    store_recommendation_to_db(meals)
    
    return redirect("/recipes")


if __name__ == "__main__":
    app.run(debug=True)
