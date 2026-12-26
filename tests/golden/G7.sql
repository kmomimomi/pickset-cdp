WITH "s_agg_05520eda" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_05520eda_main"."member_id" AS "key_member_id",
      COUNT("s_agg_05520eda_main"."rental_id") AS "count_rental_id"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_05520eda_main"
    WHERE
      "s_agg_05520eda_main"."rental_date" > CURRENT_DATE - INTERVAL '30' DAY
    GROUP BY
      "s_agg_05520eda_main"."member_id"
  ) AS "a_05520eda"
    ON "p"."member_id" = "a_05520eda"."key_member_id"
  WHERE
    COALESCE("a_05520eda"."count_rental_id", 0) = 0
)
SELECT
  "s_agg_05520eda"."member_id" AS "member_id"
FROM "s_agg_05520eda" AS "s_agg_05520eda"
