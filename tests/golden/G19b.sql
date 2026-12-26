WITH "s_agg_39eb3caa" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "fact_rental_progress_01ebf503"."member_id" AS "key_member_id",
      (
        COUNT(DISTINCT "s_agg_39eb3caa_main"."title_id") >= 5
      ) AS "flag_title_id"
    FROM "warehouse"."fact_rental_lines" AS "s_agg_39eb3caa_main"
    LEFT JOIN "warehouse"."fact_rental_progress" AS "fact_rental_progress_01ebf503"
      ON "s_agg_39eb3caa_main"."rental_id" = "fact_rental_progress_01ebf503"."rental_id"
    GROUP BY
      "fact_rental_progress_01ebf503"."member_id"
  ) AS "a_39eb3caa"
    ON "p"."member_id" = "a_39eb3caa"."key_member_id"
  WHERE
    COALESCE("a_39eb3caa"."flag_title_id", FALSE)
)
SELECT
  "s_agg_39eb3caa"."member_id" AS "member_id"
FROM "s_agg_39eb3caa" AS "s_agg_39eb3caa"
