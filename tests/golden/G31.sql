WITH "s_agg_04bcbefb" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "fact_rental_progress_7b23b6de"."member_id" AS "key_member_id",
      COUNT("s_agg_04bcbefb_main"."line_id") AS "count_line_id"
    FROM "warehouse"."fact_rental_lines" AS "s_agg_04bcbefb_main"
    LEFT JOIN "warehouse"."fact_rental_progress" AS "fact_rental_progress_7b23b6de"
      ON "s_agg_04bcbefb_main"."rental_id" = "fact_rental_progress_7b23b6de"."rental_id"
    LEFT JOIN "warehouse"."dim_members" AS "dim_members_89531332"
      ON "fact_rental_progress_7b23b6de"."member_id" = "dim_members_89531332"."member_id"
    WHERE
      "dim_members_89531332"."membership_tier" = 'GOLD'
    GROUP BY
      "fact_rental_progress_7b23b6de"."member_id"
  ) AS "a_04bcbefb"
    ON "p"."member_id" = "a_04bcbefb"."key_member_id"
  WHERE
    COALESCE("a_04bcbefb"."count_line_id", 0) >= 3
)
SELECT
  "s_agg_04bcbefb"."member_id" AS "member_id"
FROM "s_agg_04bcbefb" AS "s_agg_04bcbefb"
