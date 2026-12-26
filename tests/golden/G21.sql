WITH "s_attr_f3ace995" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."last_login_at" > CURRENT_DATE - INTERVAL '90' DAY
)
SELECT
  "s_attr_f3ace995"."member_id" AS "member_id"
FROM "s_attr_f3ace995" AS "s_attr_f3ace995"
