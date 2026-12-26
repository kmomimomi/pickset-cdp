WITH "s_agg_be727fa0" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "fact_rental_progress_bb9bcd4b"."member_id" AS "key_member_id",
      COUNT("s_agg_be727fa0_main"."line_id") AS "count_line_id"
    FROM "warehouse"."fact_rental_lines" AS "s_agg_be727fa0_main"
    LEFT JOIN "warehouse"."fact_rental_progress" AS "fact_rental_progress_bb9bcd4b"
      ON "s_agg_be727fa0_main"."rental_id" = "fact_rental_progress_bb9bcd4b"."rental_id"
    LEFT JOIN "warehouse"."dim_titles" AS "dim_titles_2bd7e2be"
      ON "s_agg_be727fa0_main"."title_id" = "dim_titles_2bd7e2be"."title_id"
    WHERE
      "fact_rental_progress_bb9bcd4b"."rental_date" > CURRENT_DATE - INTERVAL '90' DAY
      AND "dim_titles_2bd7e2be"."category" = 'DVD'
    GROUP BY
      "fact_rental_progress_bb9bcd4b"."member_id"
  ) AS "a_be727fa0"
    ON "p"."member_id" = "a_be727fa0"."key_member_id"
  WHERE
    COALESCE("a_be727fa0"."count_line_id", 0) >= 3
)
SELECT
  "s_agg_be727fa0"."member_id" AS "member_id"
FROM "s_agg_be727fa0" AS "s_agg_be727fa0"
