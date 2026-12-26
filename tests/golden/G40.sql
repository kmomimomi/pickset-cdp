WITH "s_attr_61de8fdf" AS (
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
        AND EXISTS(
          SELECT
            1 AS "1"
          FROM "warehouse"."fact_rental_lines" AS "fact_rental_lines_1521fa27"
          WHERE
            "fact_rental_lines_1521fa27"."rental_id" = "fact_rental_progress_72159461"."rental_id"
            AND "fact_rental_lines_1521fa27"."title_id" = 'T1'
            AND NOT "fact_rental_lines_1521fa27"."rental_date" IS NULL
        )
    )
)
SELECT
  "s_attr_61de8fdf"."member_id" AS "member_id"
FROM "s_attr_61de8fdf" AS "s_attr_61de8fdf"
