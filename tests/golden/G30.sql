WITH "s_agg_8e049884" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "fact_rental_progress_839ec07b"."member_id" AS "key_member_id",
      COUNT("s_agg_8e049884_main"."line_id") AS "count_line_id"
    FROM "warehouse"."fact_rental_lines" AS "s_agg_8e049884_main"
    LEFT JOIN "warehouse"."fact_rental_progress" AS "fact_rental_progress_839ec07b"
      ON "s_agg_8e049884_main"."rental_id" = "fact_rental_progress_839ec07b"."rental_id"
    LEFT JOIN "warehouse"."dim_titles_history" AS "dim_titles_history_5333877c"
      ON "s_agg_8e049884_main"."title_id" = "dim_titles_history_5333877c"."title_id"
      AND "s_agg_8e049884_main"."rental_date" >= "dim_titles_history_5333877c"."valid_from"
      AND "s_agg_8e049884_main"."rental_date" < "dim_titles_history_5333877c"."valid_to"
    WHERE
      "s_agg_8e049884_main"."rental_date" < "dim_titles_history_5333877c"."valid_to"
    GROUP BY
      "fact_rental_progress_839ec07b"."member_id"
  ) AS "a_8e049884"
    ON "p"."member_id" = "a_8e049884"."key_member_id"
  WHERE
    COALESCE("a_8e049884"."count_line_id", 0) >= 1
)
SELECT
  "s_agg_8e049884"."member_id" AS "member_id"
FROM "s_agg_8e049884" AS "s_agg_8e049884"
