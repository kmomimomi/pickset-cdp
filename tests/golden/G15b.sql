WITH "s_agg_43ba5c29" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_43ba5c29_main"."member_id" AS "key_member_id",
      COUNT("s_agg_43ba5c29_main"."rental_id") AS "count_rental_id"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_43ba5c29_main"
    WHERE
      "s_agg_43ba5c29_main"."rental_date" > CURRENT_DATE + INTERVAL '7' DAY
    GROUP BY
      "s_agg_43ba5c29_main"."member_id"
  ) AS "a_43ba5c29"
    ON "p"."member_id" = "a_43ba5c29"."key_member_id"
  WHERE
    COALESCE("a_43ba5c29"."count_rental_id", 0) >= 1
)
SELECT
  "s_agg_43ba5c29"."member_id" AS "member_id"
FROM "s_agg_43ba5c29" AS "s_agg_43ba5c29"
