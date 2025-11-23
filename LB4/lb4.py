import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv('vgsales.csv')
print("=== Загальна інформація про набір даних ===")
print(df.info())
print(df.describe())
print(df.head())
print("===========================================\n")

print("=== Фільтрація ===")
df_filtered = df[df['Year'] > 2010]
print(df_filtered)
print("==================\n")

print("=== Топ-10 ігор за глобальними продажами ===")
top10 = df.sort_values(by='Global_Sales', ascending=False).head(10)
print(top10[['Name', 'Global_Sales']])
print("============================================\n")

top10.plot(kind='bar', x='Name', y='Global_Sales', legend=False)
plt.title("Top 10 відеоігор за глобальними продажами")
plt.ylabel("Продажі (млн)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

print("=== 5 країн з найменшою площею ===")
games_per_year = df.groupby('Year')['Name'].count()
print("Кількість ігор за роками:")
print(games_per_year)
print("==================================\n")

print("=== Середня тривалість життя за регіонами ===")
top_publisher = df['Publisher'].value_counts().idxmax()
count_publisher = df['Publisher'].value_counts().max()
print("Найбільше ігор випустила компанія:", top_publisher, "-", count_publisher, "ігор")
print("=============================================\n")

print("=== Створення нового стовпця Population per km² як співвідношення населення до площі ===")
avg_sales = df[['NA_Sales', 'EU_Sales', 'JP_Sales']].mean()
print("Середні продажі по регіонах:")
print(avg_sales)
print("========================================================================================\n")

genre_counts = df['Genre'].value_counts()
genre_counts.plot(kind='bar')
plt.title("Кількість ігор за жанрами")
plt.xlabel("Жанр")
plt.ylabel("Кількість ігор")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

df_filtered = df[df['Year'] > 2010]
df_filtered.to_csv('filtered_games.csv', index=False)
print("\nФайл filtered_games.csv успішно збережено\n")

print("=== Перевірка експорту ===")
df_filtered = pd.read_csv('filtered_games.csv')
print(df[["Name", "Year"]].head())
print()
print(df_filtered[["Name", "Year"]].head())
print("==========================")