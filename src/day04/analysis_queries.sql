SELECT
    store,
    type,
    ROUND(SUM(weekly_sales), 2) AS total_Sales
FROM facto_weekly_sales
GROUP BY store, type
ORDER BY total_sales DESC
LIMIT 10;



SELECT 
    is_holiday,
    ROUND(AVG(weekly_sales), 2) AS average_weekly_sales,
    ROUND(SUM(weekly_sales), 2) AS total_sales,
    COUNT(*) AS record_count
FROM fact_weekly_sales
GROUP BY is_holiday
ORDER BY is_holiday DESC;


WITH monthly_ranked AS (
    SELECT
        year_month,
        store,
        total_sales,
        RANK() OVER (
            PARTITION BY year_month
            ORDER BY total_sales DESC
        ) AS sales_rank
    FROM agg_monthly_store_sales
)
SELECT 
    year_month,
    store,
    total_sales,
    sales_rank

FROM monthly_ranked
WHERE sales_rank <= 3
ORDER BY year_month, sales_rank;


SELECT
    type,
    ROUND(AVG(weekly_sales), 2) AS average_weekly_sales,
    ROUND(AVG(sales_per_1000_sq_ft), 2) AS avg_sales_per_1000_sq_ft
FROM fact_weekly_sales
GROUP BY type
ORDER BY average_weekly_sales DESC;

