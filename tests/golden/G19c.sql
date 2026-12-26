WITH "s_agg_2bf0e9a5" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "fact_rental_progress_5110d2dc"."member_id" AS "key_member_id",
      (
        COUNT(DISTINCT "s_agg_2bf0e9a5_main"."title_id") >= (
          SELECT
            COUNT("t"."title_id") AS "_col_0"
          FROM "warehouse"."dim_titles" AS "t"
          WHERE
            "t"."category" = 'DVD'
        )
      ) AS "flag_title_id"
    FROM "warehouse"."fact_rental_lines" AS "s_agg_2bf0e9a5_main"
    LEFT JOIN "warehouse"."fact_rental_progress" AS "fact_rental_progress_5110d2dc"
      ON "s_agg_2bf0e9a5_main"."rental_id" = "fact_rental_progress_5110d2dc"."rental_id"
    GROUP BY
      "fact_rental_progress_5110d2dc"."member_id"
  ) AS "a_2bf0e9a5"
    ON "p"."member_id" = "a_2bf0e9a5"."key_member_id"
  WHERE
    "a_2bf0e9a5"."flag_title_id"
)
SELECT
  "s_agg_2bf0e9a5"."member_id" AS "member_id"
FROM "s_agg_2bf0e9a5" AS "s_agg_2bf0e9a5"
