WITH "s_agg_3e69fc82" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_3e69fc82_main"."member_id" AS "key_member_id",
      COUNT("s_agg_3e69fc82_main"."rental_id") AS "count_rental_id"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_3e69fc82_main"
    WHERE
      EXISTS(
        SELECT
          1 AS "1"
        FROM "warehouse"."fact_rental_lines" AS "fact_rental_lines_05ce3326"
        LEFT JOIN "warehouse"."dim_titles" AS "dim_titles_99a785b6"
          ON "fact_rental_lines_05ce3326"."title_id" = "dim_titles_99a785b6"."title_id"
        WHERE
          "fact_rental_lines_05ce3326"."rental_id" = "s_agg_3e69fc82_main"."rental_id"
          AND "dim_titles_99a785b6"."category" = 'DVD'
      )
    GROUP BY
      "s_agg_3e69fc82_main"."member_id"
  ) AS "a_3e69fc82"
    ON "p"."member_id" = "a_3e69fc82"."key_member_id"
  WHERE
    COALESCE("a_3e69fc82"."count_rental_id", 0) >= 3
)
SELECT
  "s_agg_3e69fc82"."member_id" AS "member_id"
FROM "s_agg_3e69fc82" AS "s_agg_3e69fc82"
