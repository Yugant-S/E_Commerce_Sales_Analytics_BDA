"""
spark_processing.py
───────────────────
Full PySpark pipeline for the E-Commerce Sales Analytics project.

Pipeline:
  data/sales.csv  →  PySpark transformations  →  processed/*.csv

Usage:
  python spark_processing.py
"""

import os
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, IntegerType, DateType

# ═══════════════════════════════════════════════════════════════════════════════
# 0. Initialise Spark Session
# ═══════════════════════════════════════════════════════════════════════════════
spark = (
    SparkSession.builder
    .appName("ECommerce_Sales_Analytics")
    .master("local[*]")                          # use all local CPU cores
    .config("spark.sql.shuffle.partitions", "4") # keep it light for local runs
    .getOrCreate()
)

# Set log level to only show actual problems, not shutdown warnings
spark.sparkContext.setLogLevel("OFF")
print("✅  Spark session started.")

# ═══════════════════════════════════════════════════════════════════════════════
# 1. Load CSV
# ═══════════════════════════════════════════════════════════════════════════════
RAW_PATH       = "data/sales.csv"
PROCESSED_DIR  = "processed"
os.makedirs(PROCESSED_DIR, exist_ok=True)

df_raw = (
    spark.read
    .option("header", "true")
    .option("inferSchema", "true")
    .csv(RAW_PATH)
)
print(f"✅  Loaded raw data  →  {df_raw.count()} rows, {len(df_raw.columns)} columns")
df_raw.printSchema()

# ═══════════════════════════════════════════════════════════════════════════════
# 2. Data Preparation
# ═══════════════════════════════════════════════════════════════════════════════

# 2a. Cast columns to correct types (inferSchema sometimes mis-guesses strings)
df = (
    df_raw
    .withColumn("Price",    F.col("Price").cast(DoubleType()))
    .withColumn("Quantity", F.col("Quantity").cast(IntegerType()))
    .withColumn("Date",     F.to_date(F.col("Date"), "yyyy-MM-dd"))   # proper DateType
)

# 2b. Drop rows where critical numeric columns are null (from intentional 2 % noise)
before = df.count()
df = df.dropna(subset=["Price", "Quantity", "Date"])
after  = df.count()
print(f"✅  Null rows removed  →  {before - after} rows dropped  ({after} remaining)")

# 2c. Sanity filter: remove rows with non-positive Price or Quantity
df = df.filter((F.col("Price") > 0) & (F.col("Quantity") > 0))
print(f"✅  Cleaned data  →  {df.count()} rows after sanity filter")

# ═══════════════════════════════════════════════════════════════════════════════
# 3. Feature Engineering
# ═══════════════════════════════════════════════════════════════════════════════
df = df.withColumn("Revenue", F.round(F.col("Price") * F.col("Quantity"), 2))

# Derived time columns (used for trend aggregations)
df = (
    df
    .withColumn("Year",       F.year("Date"))
    .withColumn("Month",      F.month("Date"))
    .withColumn("YearMonth",  F.date_format("Date", "yyyy-MM"))  # e.g. "2023-03"
)
print("✅  Feature engineering done  (Revenue, Year, Month, YearMonth)")

# Cache the enriched dataframe – will be re-used many times below
df.cache()

# ═══════════════════════════════════════════════════════════════════════════════
# 4. Core Aggregations
# ═══════════════════════════════════════════════════════════════════════════════

# ── Helper: save a single-partition CSV ──────────────────────────────────────
def save_csv(spark_df, name: str):
    """
    Converts a small Spark DF to Pandas and writes it as a single tidy CSV.
    Avoids the multi-part Spark output which confuses Pandas readers.
    """
    out_path = os.path.join(PROCESSED_DIR, f"{name}.csv")
    spark_df.toPandas().to_csv(out_path, index=False)
    print(f"   💾  Saved  →  {out_path}")


# ── 4.1  Total Revenue ────────────────────────────────────────────────────────
total_revenue = df.agg(F.round(F.sum("Revenue"), 2).alias("TotalRevenue"))
save_csv(total_revenue, "total_revenue")

# ── 4.2  Top 10 Products by Revenue ──────────────────────────────────────────
top10_products = (
    df.groupBy("Product", "Category")
      .agg(F.round(F.sum("Revenue"), 2).alias("TotalRevenue"))
      .orderBy(F.desc("TotalRevenue"))
      .limit(10)
)
save_csv(top10_products, "top10_products")

# ── 4.3  Revenue by Category ──────────────────────────────────────────────────
revenue_by_category = (
    df.groupBy("Category")
      .agg(F.round(F.sum("Revenue"), 2).alias("TotalRevenue"))
      .orderBy(F.desc("TotalRevenue"))
)
save_csv(revenue_by_category, "revenue_by_category")

# ── 4.4  Revenue by City ──────────────────────────────────────────────────────
revenue_by_city = (
    df.groupBy("City")
      .agg(F.round(F.sum("Revenue"), 2).alias("TotalRevenue"))
      .orderBy(F.desc("TotalRevenue"))
)
save_csv(revenue_by_city, "revenue_by_city")

# ── 4.5  Revenue Trend over Time (Date-wise) ──────────────────────────────────
revenue_trend_daily = (
    df.groupBy("Date")
      .agg(F.round(F.sum("Revenue"), 2).alias("DailyRevenue"))
      .orderBy("Date")
)
save_csv(revenue_trend_daily, "revenue_trend_daily")

# ═══════════════════════════════════════════════════════════════════════════════
# 5. Additional Aggregations
# ═══════════════════════════════════════════════════════════════════════════════

# ── 5.1  Top Customers by Total Spending ──────────────────────────────────────
top_customers = (
    df.groupBy("CustomerID")
      .agg(
          F.round(F.sum("Revenue"), 2).alias("TotalSpending"),
          F.count("OrderID").alias("TotalOrders"),
      )
      .orderBy(F.desc("TotalSpending"))
      .limit(20)
)
save_csv(top_customers, "top_customers")

# ── 5.2  Average Order Value (AOV) ────────────────────────────────────────────
# AOV = Total Revenue / Total Number of Orders
aov = df.agg(
    F.round(F.sum("Revenue") / F.count("OrderID"), 2).alias("AOV"),
    F.count("OrderID").alias("TotalOrders"),
    F.round(F.sum("Revenue"), 2).alias("TotalRevenue"),
)
save_csv(aov, "aov")

# ── 5.3  Most Sold Products (by Quantity) ─────────────────────────────────────
most_sold_products = (
    df.groupBy("Product", "Category")
      .agg(F.sum("Quantity").alias("TotalQuantity"))
      .orderBy(F.desc("TotalQuantity"))
      .limit(10)
)
save_csv(most_sold_products, "most_sold_products")

# ── 5.4  Monthly Revenue Trend ────────────────────────────────────────────────
monthly_revenue = (
    df.groupBy("YearMonth")
      .agg(F.round(F.sum("Revenue"), 2).alias("MonthlyRevenue"))
      .orderBy("YearMonth")
)
save_csv(monthly_revenue, "monthly_revenue")

# ── 5.5  Category Contribution (%) to Total Revenue ──────────────────────────
total_rev_val = df.agg(F.sum("Revenue")).collect()[0][0]

category_contribution = (
    df.groupBy("Category")
      .agg(F.round(F.sum("Revenue"), 2).alias("TotalRevenue"))
      .withColumn(
          "ContributionPct",
          F.round((F.col("TotalRevenue") / total_rev_val) * 100, 2)
      )
      .orderBy(F.desc("ContributionPct"))
)
save_csv(category_contribution, "category_contribution")

# ── Bonus: Full enriched dataset (for dashboard filters) ─────────────────────
# Save a cleaned version of the full dataset for the dashboard's filter widgets
save_csv(
    df.select("OrderID","CustomerID","Product","Category",
              "Price","Quantity","City","Date","Revenue","YearMonth"),
    "sales_clean"
)

# ═══════════════════════════════════════════════════════════════════════════════
# 6. Done
# ═══════════════════════════════════════════════════════════════════════════════
print("\n🎉  All processed files written to  →  processed/")
spark.stop()
print("✅  Spark session stopped.")