WITH "s_agg_69bb5dd2" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_69bb5dd2_main"."member_id" AS "key_member_id",
      COUNT("s_agg_69bb5dd2_main"."payment_id") AS "count_payment_id"
    FROM "warehouse"."fact_payments" AS "s_agg_69bb5dd2_main"
    GROUP BY
      "s_agg_69bb5dd2_main"."member_id"
  ) AS "a_69bb5dd2"
    ON "p"."member_id" = "a_69bb5dd2"."key_member_id"
  WHERE
    COALESCE("a_69bb5dd2"."count_payment_id", 0) >= 2
)
SELECT
  "s_agg_69bb5dd2"."member_id" AS "member_id"
FROM "s_agg_69bb5dd2" AS "s_agg_69bb5dd2"
