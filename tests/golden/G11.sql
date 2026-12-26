WITH "s_attr_c92248e6" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    NOT "p"."member_id" IS NULL
), "s_attr_39abe67f" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."age_group" = '40代'
), "s_agg_15dd58bd" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_15dd58bd_main"."member_id" AS "key_member_id",
      COUNT("s_agg_15dd58bd_main"."rental_id") AS "count_rental_id"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_15dd58bd_main"
    WHERE
      "s_agg_15dd58bd_main"."title" ILIKE '%DVD%'
    GROUP BY
      "s_agg_15dd58bd_main"."member_id"
  ) AS "a_15dd58bd"
    ON "p"."member_id" = "a_15dd58bd"."key_member_id"
  WHERE
    COALESCE("a_15dd58bd"."count_rental_id", 0) >= 1
), "n_union_b63ff588" AS (
  SELECT
    "s_attr_39abe67f"."member_id" AS "member_id"
  FROM "s_attr_39abe67f" AS "s_attr_39abe67f"
  UNION
  SELECT
    "s_agg_15dd58bd"."member_id" AS "member_id"
  FROM "s_agg_15dd58bd" AS "s_agg_15dd58bd"
), "n_except_87e53960" AS (
  SELECT
    "s_attr_c92248e6"."member_id" AS "member_id"
  FROM "s_attr_c92248e6" AS "s_attr_c92248e6"
  EXCEPT
  SELECT
    "n_union_b63ff588"."member_id" AS "member_id"
  FROM "n_union_b63ff588" AS "n_union_b63ff588"
)
SELECT
  "n_except_87e53960"."member_id" AS "member_id"
FROM "n_except_87e53960" AS "n_except_87e53960"
