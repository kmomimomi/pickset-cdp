WITH "s_agg_5490b0a8" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_5490b0a8_main"."member_id" AS "key_member_id",
      COUNT("s_agg_5490b0a8_main"."rental_id") AS "count_rental_id"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_5490b0a8_main"
    WHERE
      "s_agg_5490b0a8_main"."rental_date" > CURRENT_DATE - INTERVAL '365' DAY
    GROUP BY
      "s_agg_5490b0a8_main"."member_id"
  ) AS "a_5490b0a8"
    ON "p"."member_id" = "a_5490b0a8"."key_member_id"
  WHERE
    COALESCE("a_5490b0a8"."count_rental_id", 0) >= 20
), "s_agg_05520eda" AS (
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
), "n_intersect_486b1260" AS (
  SELECT
    "s_agg_5490b0a8"."member_id" AS "member_id"
  FROM "s_agg_5490b0a8" AS "s_agg_5490b0a8"
  INTERSECT
  SELECT
    "s_agg_05520eda"."member_id" AS "member_id"
  FROM "s_agg_05520eda" AS "s_agg_05520eda"
)
SELECT
  "n_intersect_486b1260"."member_id" AS "member_id"
FROM "n_intersect_486b1260" AS "n_intersect_486b1260"
