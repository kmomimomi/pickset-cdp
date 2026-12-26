WITH "s_attr_ef39012f" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN "warehouse"."dim_prefecture" AS "dim_prefecture_4ba88a14"
    ON "p"."prefecture_id" = "dim_prefecture_4ba88a14"."prefecture_id"
  WHERE
    "dim_prefecture_4ba88a14"."region" = '関東'
)
SELECT
  "s_attr_ef39012f"."member_id" AS "member_id"
FROM "s_attr_ef39012f" AS "s_attr_ef39012f"
