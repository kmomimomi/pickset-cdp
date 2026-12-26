WITH "s_agg_6655d161" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "fact_rental_progress_ef5e04db"."member_id" AS "key_member_id",
      COUNT("s_agg_6655d161_main"."line_id") AS "count_line_id"
    FROM "warehouse"."fact_rental_lines" AS "s_agg_6655d161_main"
    LEFT JOIN "warehouse"."fact_rental_progress" AS "fact_rental_progress_ef5e04db"
      ON "s_agg_6655d161_main"."rental_id" = "fact_rental_progress_ef5e04db"."rental_id"
    GROUP BY
      "fact_rental_progress_ef5e04db"."member_id"
  ) AS "a_6655d161"
    ON "p"."member_id" = "a_6655d161"."key_member_id"
  WHERE
    COALESCE("a_6655d161"."count_line_id", 0) >= 3
)
SELECT
  "s_agg_6655d161"."member_id" AS "member_id"
FROM "s_agg_6655d161" AS "s_agg_6655d161"
