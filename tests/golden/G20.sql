WITH "s_attr_1a6c7d00" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."member_id" >= 'M0001000'
)
SELECT
  "s_attr_1a6c7d00"."member_id" AS "member_id"
FROM "s_attr_1a6c7d00" AS "s_attr_1a6c7d00"
