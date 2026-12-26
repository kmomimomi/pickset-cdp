WITH "s_agg_15f460d4" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_15f460d4_main"."member_id" AS "key_member_id",
      COUNT("s_agg_15f460d4_main"."rental_id") AS "count_rental_id"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_15f460d4_main"
    WHERE
      "s_agg_15f460d4_main"."return_date" > "s_agg_15f460d4_main"."due_date"
    GROUP BY
      "s_agg_15f460d4_main"."member_id"
  ) AS "a_15f460d4"
    ON "p"."member_id" = "a_15f460d4"."key_member_id"
  WHERE
    COALESCE("a_15f460d4"."count_rental_id", 0) >= 1
)
SELECT
  "s_agg_15f460d4"."member_id" AS "member_id"
FROM "s_agg_15f460d4" AS "s_agg_15f460d4"
