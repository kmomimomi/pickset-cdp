WITH "s_attr_b23a05c3" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."membership_tier" = 'GOLD'
), "s_agg_2f6e9bf6" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_2f6e9bf6_main"."member_id" AS "key_member_id",
      SUM("s_agg_2f6e9bf6_main"."dvd_bluray_items") AS "sum_dvd_bluray_items"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_2f6e9bf6_main"
    GROUP BY
      "s_agg_2f6e9bf6_main"."member_id"
  ) AS "a_2f6e9bf6"
    ON "p"."member_id" = "a_2f6e9bf6"."key_member_id"
  WHERE
    COALESCE("a_2f6e9bf6"."sum_dvd_bluray_items", 0) >= 10
), "n_union_c4e70648" AS (
  SELECT
    "s_attr_b23a05c3"."member_id" AS "member_id"
  FROM "s_attr_b23a05c3" AS "s_attr_b23a05c3"
  UNION
  SELECT
    "s_agg_2f6e9bf6"."member_id" AS "member_id"
  FROM "s_agg_2f6e9bf6" AS "s_agg_2f6e9bf6"
)
SELECT
  "n_union_c4e70648"."member_id" AS "member_id"
FROM "n_union_c4e70648" AS "n_union_c4e70648"
