import os
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

os.environ["JAVA_HOME"] = r"C:\Program Files\Java\jdk-17"
os.environ["PATH"] = os.environ["JAVA_HOME"] + r"\bin;" + os.environ["PATH"]

spark = SparkSession.builder \
    .appName("MovieLens Analysis") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")


movies_raw = spark.read \
    .option("delimiter", "::") \
    .option("inferSchema", "true") \
    .csv("ml-1m/movies.dat")

ratings_raw = spark.read \
    .option("delimiter", "::") \
    .option("inferSchema", "true") \
    .csv("ml-1m/ratings.dat")

users_raw = spark.read \
    .option("delimiter", "::") \
    .option("inferSchema", "true") \
    .csv("ml-1m/users.dat")

movies = movies_raw.toDF("MovieID", "Title", "Genres")
ratings = ratings_raw.toDF("UserID", "MovieID", "Rating", "Timestamp")
users = users_raw.toDF("UserID", "Gender", "Age", "Occupation", "ZipCode")

print("=== RAW SCHEMA ===")
movies.printSchema()
ratings.printSchema()
users.printSchema()

print("=== RAW ROWS SAMPLES ===")
movies.show(5, truncate=False)
ratings.show(5, truncate=False)
users.show(5, truncate=False)


ratings = ratings.withColumn("Rating", F.col("Rating").cast("double"))
users = users.withColumn("Age", F.col("Age").cast("int"))

print("\n=== MISSING VALUES (RAW) ===")

def show_missing(df, df_name):
    missing_df = df.select([
        F.count(F.when(F.col(c).isNull(), c)).alias(c)
        for c in df.columns
    ])
    print(f"\nMissing values in {df_name}:")
    missing_df.show(truncate=False)

show_missing(movies, "movies")
show_missing(ratings, "ratings")
show_missing(users, "users")

print("\n=== ROW COUNTS BEFORE CLEANING ===")
print("movies_raw:", movies.count())
print("ratings_raw:", ratings.count())
print("users_raw:", users.count())

movies_clean = movies.na.drop(subset=["MovieID", "Title"])
ratings_clean = ratings.na.drop(subset=["UserID", "MovieID", "Rating"])
users_clean = users.na.drop(subset=["UserID", "Gender", "Age"])

print("\n=== ROW COUNTS AFTER CLEANING ===")
print("movies_clean:", movies_clean.count())
print("ratings_clean:", ratings_clean.count())
print("users_clean:", users_clean.count())

show_missing(movies_clean, "movies_clean")
show_missing(ratings_clean, "ratings_clean")
show_missing(users_clean, "users_clean")

avg_ratings = ratings_clean.groupBy("MovieID") \
    .agg(F.avg("Rating").alias("AvgRating"),
         F.count("*").alias("NumRatings"))

avg_ratings_with_titles = avg_ratings.join(movies_clean, "MovieID")

print("\n=== Average rating per movie (first 10) ===")
avg_ratings_with_titles.select("MovieID", "Title", "AvgRating", "NumRatings") \
    .orderBy("MovieID") \
    .show(10, truncate=False)

top_by_count = avg_ratings_with_titles \
    .select("MovieID", "Title", "NumRatings", "AvgRating") \
    .orderBy(F.col("NumRatings").desc())

print("\n=== Top-10 movies by number of ratings ===")
top_by_count.show(10, truncate=False)

movies_genres = movies_clean.withColumn(
    "Genre",
    F.explode(F.split(F.col("Genres"), r"\|"))
)

genre_stats = movies_genres.join(ratings_clean, "MovieID") \
    .groupBy("Genre") \
    .agg(
        F.avg("Rating").alias("AvgRating"),
        F.count("*").alias("NumRatings")
    ) \
    .orderBy(F.col("AvgRating").desc())

print("\n=== Genre rating (by average rating) ===")
genre_stats.show(truncate=False)

full_data = ratings_clean.join(users_clean, "UserID") \
    .join(movies_clean, "MovieID")

age_prefs = full_data.groupBy("Age") \
    .agg(
        F.avg("Rating").alias("AvgRating"),
        F.count("*").alias("NumRatings")
    ) \
    .orderBy("Age")

gender_prefs = full_data.groupBy("Gender") \
    .agg(
        F.avg("Rating").alias("AvgRating"),
        F.count("*").alias("NumRatings")
    ) \
    .orderBy("Gender")

age_gender_prefs = full_data.groupBy("Age", "Gender") \
    .agg(
        F.avg("Rating").alias("AvgRating"),
        F.count("*").alias("NumRatings")
    ) \
    .orderBy("Age", "Gender")

print("\n=== Preferences by age ===")
age_prefs.show(truncate=False)

print("\n=== Preferences by gender ===")
gender_prefs.show(truncate=False)

print("\n=== Preferences by age & gender ===")
age_gender_prefs.show(truncate=False)


top10_movies = avg_ratings_with_titles \
    .filter(F.col("NumRatings") > 100) \
    .select("MovieID", "Title", "AvgRating", "NumRatings") \
    .orderBy(F.col("AvgRating").desc(), F.col("NumRatings").desc()) \
    .limit(10)

print("\n=== Top-10 movies (AvgRating, NumRatings > 100) ===")
top10_movies.show(truncate=False)


sns.set(style="whitegrid")

top10_count_pdf = top_by_count.limit(10).toPandas()

plt.figure(figsize=(10, 5))
plt.barh(top10_count_pdf["Title"], top10_count_pdf["NumRatings"])
plt.gca().invert_yaxis()
plt.title("Top-10 movies by number of ratings")
plt.xlabel("Number of ratings")
plt.tight_layout()
plt.show()

genre_pdf = genre_stats.toPandas()

plt.figure(figsize=(10, 6))
plt.bar(genre_pdf["Genre"], genre_pdf["AvgRating"])
plt.xticks(rotation=45, ha="right")
plt.title("Average rating by genre")
plt.xlabel("Genre")
plt.ylabel("Average rating")
plt.tight_layout()
plt.show()

age_gender_pdf = age_gender_prefs.toPandas()

pivot_age_gender = age_gender_pdf.pivot(
    index="Age",
    columns="Gender",
    values="AvgRating"
)

plt.figure(figsize=(6, 4))
sns.heatmap(pivot_age_gender, annot=True, fmt=".2f")
plt.title("Average rating by age and gender")
plt.ylabel("Age")
plt.xlabel("Gender")
plt.tight_layout()
plt.show()

movie_stats_pdf = avg_ratings_with_titles.select("AvgRating", "NumRatings").toPandas()

plt.figure(figsize=(4, 3))
sns.heatmap(movie_stats_pdf.corr(numeric_only=True), annot=True, fmt=".2f")
plt.title("Correlation between AvgRating and NumRatings")
plt.tight_layout()
plt.show()

spark.stop()
