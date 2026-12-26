WITH "s_attr_1488d3ee" AS (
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
        AND "fact_rental_progress_72159461"."dvd_bluray_items" >= 3
    )
    AND EXISTS(
      SELECT
        1 AS "1"
      FROM "warehouse"."fact_payments" AS "fact_payments_9424a3f4"
      WHERE
        "fact_payments_9424a3f4"."member_id" = "p"."member_id"
        AND "fact_payments_9424a3f4"."amount" >= 1
    )
)
SELECT
  "s_attr_1488d3ee"."member_id" AS "member_id"
FROM "s_attr_1488d3ee" AS "s_attr_1488d3ee"
