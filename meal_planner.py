import pymysql
import pandas as pd
import requests

# MySQL connection configuration
DB_HOST = '127.0.0.1'
PORT = 3306
USER = "root"
PASSWORD = "rootroot"
DB_NAME = "recipes_db"
DB_TABLE = "recipe_data"

# Edamam API configuration
API_URL = "https://api.edamam.com/search"
APP_ID = "be2209dc"
APP_KEY = "c6486c1228c76cd80cb93930d80a6d37"

def get_meal_api_response(calories, diet=None, cuisine_type=None):
    params = {
        'q': 'meal',
        'app_id': APP_ID,
        'app_key': APP_KEY,
        'calories': f'0-{calories}',
        'to': 4,  
    }

    #  filters
    if diet:
        params['diet'] = diet  
    if cuisine_type:
        params['cuisineType'] = cuisine_type  

    response = requests.get(API_URL, params=params)
    
    if response.status_code == 200:
        return response.json()['hits']
    else:
        print("Error fetching meal recommendations.")
        return []

    

def get_meal_recommendation(calories, diet=None, cuisine_type=None) -> pd.DataFrame:
    meals = get_meal_api_response(calories, diet, cuisine_type)
    df = pd.DataFrame([meal["recipe"] for meal in meals])
    df["calories/yield"] = df["calories"] / df["yield"]

    COLS_TO_STORE_IN_DB = [
        "label",
        "source",
        "calories",
        "yield",
        "calories/yield",
    ]
    df = df[COLS_TO_STORE_IN_DB]

    return df



def create_db():
    connection = pymysql.connect(
        host=DB_HOST,
        port=PORT,
        user=USER,
        password=PASSWORD,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
            print(f"Database '{DB_NAME}' created or already exists.")
    finally:
        connection.close()


def create_table():
    connection = pymysql.connect(
        host=DB_HOST,
        port=PORT,
        user=USER,
        password=PASSWORD,
        database = DB_NAME,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {DB_TABLE} (
                id INT AUTO_INCREMENT PRIMARY KEY,
                label VARCHAR(255) UNIQUE,
                source TEXT,
                calories FLOAT,
                yield FLOAT,
                calories_per_yield FLOAT
            );
            """)
            print("Table created successfully.")

    finally:
        if connection and connection.open:
            connection.close()
            print("Connection closed.")
        else:
            print("Connection was already closed.")


def insert_meal_recommendation_to_table(df: pd.DataFrame):
    connection = pymysql.connect(
        host=DB_HOST,
        port=PORT,
        user=USER,
        password=PASSWORD,
        database=DB_NAME,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )

    try:
        with connection.cursor() as cursor:
            # Iterate through the DataFrame rows and insert into the table
            for index, row in df.iterrows():
                # Check if the record already exists
                check_sql = """
                SELECT COUNT(*) FROM recipe_data 
                WHERE label = %s AND source = %s AND calories = %s AND yield = %s AND calories_per_yield = %s
                """
                cursor.execute(check_sql, (
                    row['label'],
                    row['source'],
                    row['calories'],
                    row['yield'],
                    row['calories/yield'],
                ))

                exists = cursor.fetchone()['COUNT(*)'] > 0

                if not exists:  # Only insert if it does not exist
                    sql = """
                    INSERT INTO recipe_data (label, source, calories, yield, calories_per_yield)
                    VALUES (%s, %s, %s, %s, %s)
                    """
                    cursor.execute(sql, (
                        row['label'],
                        row['source'],
                        row['calories'],
                        row['yield'],
                        row['calories/yield'],
                    ))

        # Commit the transaction
        connection.commit()
        print(f"{len(df)} records processed. Inserted successfully.")

    except pymysql.MySQLError as e:
        print(f"Error while inserting into MySQL: {e}")

    finally:
        # Ensure the connection is closed after the operation
        if connection and connection.open:
            connection.close()
            print("Connection closed.")


def store_recommendation_to_db(meal_recommendation: pd.DataFrame):
    create_db()
    create_table()
    insert_meal_recommendation_to_table(meal_recommendation)


def get_meal_recommendation_from_db():
    connection = pymysql.connect(
        host=DB_HOST,
        port=PORT,
        user=USER,
        password=PASSWORD,
        database = DB_NAME,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )

    try:
        with connection.cursor() as cursor:
            query = f"SELECT * FROM {DB_TABLE}"
            cursor.execute(query)
            result = cursor.fetchall()  # Fetch all results
            df = pd.DataFrame(result)  # Convert to DataFrame
            return df

    except Exception as e:
        print(f"Error reading from database: {e}")
        return None

    finally:
        if connection:
            connection.close()
            print("Connection closed.")


def display_sorted_meals(calories):
    df = get_meal_recommendation_from_db()
    df["calories_per_yield"] = df["calories_per_yield"].astype(float)
    df = df[df["calories_per_yield"] <= calories]
    df.sort_values(by=["calories_per_yield"], inplace=True)
    print(df)
    return df


def main():
    while True:
        try:
            calorie_requirement = int(input("Enter your calorie requirement: "))

            meals = get_meal_recommendation(calorie_requirement) # Tabular
            store_recommendation_to_db(meals)

            display_sorted_meals(calorie_requirement)

            # # Step 5: Decision: Does the user want to modify?
            modify_choice = input("Do you want to modify your calorie input? (yes/no): ").strip().lower()
            if modify_choice == 'no':
                print("Thank you! Exiting the program.")
                break

        except ValueError:
            print("Please enter a valid number for calories.")


if __name__ == "__main__":
    main()
