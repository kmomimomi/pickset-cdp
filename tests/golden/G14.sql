WITH "s_agg_0ddd202e" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_0ddd202e_main"."member_id" AS "key_member_id",
      COUNT("s_agg_0ddd202e_main"."rental_id") AS "count_rental_id"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_0ddd202e_main"
    WHERE
      "s_agg_0ddd202e_main"."rental_date" > CURRENT_DATE - INTERVAL '90' DAY
    GROUP BY
      "s_agg_0ddd202e_main"."member_id"
  ) AS "a_0ddd202e"
    ON "p"."member_id" = "a_0ddd202e"."key_member_id"
  WHERE
    COALESCE("a_0ddd202e"."count_rental_id", 0) >= 1
)
SELECT
  "s_agg_0ddd202e"."member_id" AS "member_id"
FROM "s_agg_0ddd202e" AS "s_agg_0ddd202e"
