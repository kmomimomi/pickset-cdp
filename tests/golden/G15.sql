WITH "s_agg_918aef3a" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_918aef3a_main"."member_id" AS "key_member_id",
      COUNT("s_agg_918aef3a_main"."rental_id") AS "count_rental_id"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_918aef3a_main"
    WHERE
      "s_agg_918aef3a_main"."rental_date" > CURRENT_DATE
    GROUP BY
      "s_agg_918aef3a_main"."member_id"
  ) AS "a_918aef3a"
    ON "p"."member_id" = "a_918aef3a"."key_member_id"
  WHERE
    COALESCE("a_918aef3a"."count_rental_id", 0) >= 1
)
SELECT
  "s_agg_918aef3a"."member_id" AS "member_id"
FROM "s_agg_918aef3a" AS "s_agg_918aef3a"
