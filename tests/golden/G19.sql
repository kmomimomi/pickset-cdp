WITH "s_agg_480c519a" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "fact_rental_progress_21d8304b"."member_id" AS "key_member_id",
      (
        COUNT(DISTINCT "s_agg_480c519a_main"."title_id") >= 5
      ) AS "flag_title_id"
    FROM "warehouse"."fact_rental_lines" AS "s_agg_480c519a_main"
    LEFT JOIN "warehouse"."fact_rental_progress" AS "fact_rental_progress_21d8304b"
      ON "s_agg_480c519a_main"."rental_id" = "fact_rental_progress_21d8304b"."rental_id"
    GROUP BY
      "fact_rental_progress_21d8304b"."member_id"
  ) AS "a_480c519a"
    ON "p"."member_id" = "a_480c519a"."key_member_id"
  WHERE
    "a_480c519a"."flag_title_id"
)
SELECT
  "s_agg_480c519a"."member_id" AS "member_id"
FROM "s_agg_480c519a" AS "s_agg_480c519a"
