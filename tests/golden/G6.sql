WITH "s_agg_15fbf723" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_15fbf723_main"."member_id" AS "key_member_id",
      SUM("s_agg_15fbf723_main"."dvd_bluray_items") AS "sum_dvd_bluray_items"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_15fbf723_main"
    WHERE
      "s_agg_15fbf723_main"."rental_date" > CURRENT_DATE - INTERVAL '90' DAY
    GROUP BY
      "s_agg_15fbf723_main"."member_id"
  ) AS "a_15fbf723"
    ON "p"."member_id" = "a_15fbf723"."key_member_id"
  WHERE
    COALESCE("a_15fbf723"."sum_dvd_bluray_items", 0) >= 10
)
SELECT
  "s_agg_15fbf723"."member_id" AS "member_id"
FROM "s_agg_15fbf723" AS "s_agg_15fbf723"
