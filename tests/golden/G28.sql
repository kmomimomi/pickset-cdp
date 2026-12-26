WITH "s_attr_69ac6394" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN "warehouse"."dim_prefecture" AS "dim_prefecture_4ba88a14"
    ON "p"."prefecture_id" = "dim_prefecture_4ba88a14"."prefecture_id"
  WHERE
    "dim_prefecture_4ba88a14"."region" = '関東'
    AND EXISTS(
      SELECT
        1 AS "1"
      FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress_72159461"
      WHERE
        "fact_rental_progress_72159461"."member_id" = "p"."member_id"
        AND "fact_rental_progress_72159461"."return_date" > "fact_rental_progress_72159461"."due_date"
    )
)
SELECT
  "s_attr_69ac6394"."member_id" AS "member_id"
FROM "s_attr_69ac6394" AS "s_attr_69ac6394"
