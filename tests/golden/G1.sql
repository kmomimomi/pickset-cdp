WITH "s_attr_39abe67f" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."age_group" = '40代'
)
SELECT
  "s_attr_39abe67f"."member_id" AS "member_id"
FROM "s_attr_39abe67f" AS "s_attr_39abe67f"
