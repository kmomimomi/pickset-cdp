WITH "s_agg_76d29f90" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "fact_rental_progress_26dc2395"."member_id" AS "key_member_id",
      SUM("dim_titles_history_4959fb13"."rental_price") AS "sum_rental_price"
    FROM "warehouse"."fact_rental_lines" AS "s_agg_76d29f90_main"
    LEFT JOIN "warehouse"."fact_rental_progress" AS "fact_rental_progress_26dc2395"
      ON "s_agg_76d29f90_main"."rental_id" = "fact_rental_progress_26dc2395"."rental_id"
    LEFT JOIN "warehouse"."dim_titles_history" AS "dim_titles_history_4959fb13"
      ON "s_agg_76d29f90_main"."title_id" = "dim_titles_history_4959fb13"."title_id"
      AND "s_agg_76d29f90_main"."rental_date" >= "dim_titles_history_4959fb13"."valid_from"
      AND "s_agg_76d29f90_main"."rental_date" < "dim_titles_history_4959fb13"."valid_to"
    GROUP BY
      "fact_rental_progress_26dc2395"."member_id"
  ) AS "a_76d29f90"
    ON "p"."member_id" = "a_76d29f90"."key_member_id"
  WHERE
    COALESCE("a_76d29f90"."sum_rental_price", 0) >= 3000
)
SELECT
  "s_agg_76d29f90"."member_id" AS "member_id"
FROM "s_agg_76d29f90" AS "s_agg_76d29f90"
