WITH "s_agg_fada62d2" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_fada62d2_main"."member_id" AS "key_member_id",
      COUNT("s_agg_fada62d2_main"."rental_id") AS "count_rental_id"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_fada62d2_main"
    WHERE
      "s_agg_fada62d2_main"."rental_date" >= CAST('2026-08-13' AS DATE)
    GROUP BY
      "s_agg_fada62d2_main"."member_id"
  ) AS "a_fada62d2"
    ON "p"."member_id" = "a_fada62d2"."key_member_id"
  WHERE
    COALESCE("a_fada62d2"."count_rental_id", 0) >= 1
)
SELECT
  "s_agg_fada62d2"."member_id" AS "member_id"
FROM "s_agg_fada62d2" AS "s_agg_fada62d2"
