WITH "s_attr_58c3a8e3" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."account_created_at" > CURRENT_DATE - INTERVAL '90' DAY
)
SELECT
  "s_attr_58c3a8e3"."member_id" AS "member_id"
FROM "s_attr_58c3a8e3" AS "s_attr_58c3a8e3"
