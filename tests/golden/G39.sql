WITH "s_attr_5b9d4e83" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    EXISTS(
      SELECT
        1 AS "1"
      FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress_72159461"
      WHERE
        "fact_rental_progress_72159461"."member_id" = "p"."member_id"
        AND NOT "fact_rental_progress_72159461"."return_date" IS NULL
        AND (
          "fact_rental_progress_72159461"."dvd_bluray_items" >= 3
          OR "p"."age_group" = '40代'
        )
    )
)
SELECT
  "s_attr_5b9d4e83"."member_id" AS "member_id"
FROM "s_attr_5b9d4e83" AS "s_attr_5b9d4e83"
