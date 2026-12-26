WITH "s_attr_c82c57df" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."account_created_at" >= CURRENT_DATE - INTERVAL '90' DAY
)
SELECT
  "s_attr_c82c57df"."member_id" AS "member_id"
FROM "s_attr_c82c57df" AS "s_attr_c82c57df"
