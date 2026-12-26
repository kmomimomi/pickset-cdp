WITH "s_attr_1124b19a" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."membership_tier" = ''
)
SELECT
  "s_attr_1124b19a"."member_id" AS "member_id"
FROM "s_attr_1124b19a" AS "s_attr_1124b19a"
