WITH "s_attr_f667fce8" AS (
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
        AND CAST("fact_rental_progress_72159461"."rental_date" AS DATE) >= CURRENT_DATE - 90
    )
)
SELECT
  "s_attr_f667fce8"."member_id" AS "member_id"
FROM "s_attr_f667fce8" AS "s_attr_f667fce8"
