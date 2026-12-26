WITH "s_attr_55866ba6" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."age_group" = '40代'
)
SELECT
  "s_attr_55866ba6"."member_id" AS "member_id"
FROM "s_attr_55866ba6" AS "s_attr_55866ba6"
