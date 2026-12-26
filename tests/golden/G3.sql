WITH "s_attr_016288ba" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."last_login_at" IS NULL
)
SELECT
  "s_attr_016288ba"."member_id" AS "member_id"
FROM "s_attr_016288ba" AS "s_attr_016288ba"
