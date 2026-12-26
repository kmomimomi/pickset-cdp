WITH "s_attr_04401780" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."age_group" IN ('40代', '50代')
)
SELECT
  "s_attr_04401780"."member_id" AS "member_id"
FROM "s_attr_04401780" AS "s_attr_04401780"
