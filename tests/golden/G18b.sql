WITH "s_agg_6d628804" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_6d628804_main"."member_id" AS "key_member_id",
      COUNT("s_agg_6d628804_main"."rental_id") AS "count_rental_id"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_6d628804_main"
    WHERE
      (
        SELECT
          COUNT("l"."line_id") AS "_col_0"
        FROM "warehouse"."fact_rental_lines" AS "l"
        WHERE
          "l"."rental_id" = "s_agg_6d628804_main"."rental_id"
      ) >= 3
    GROUP BY
      "s_agg_6d628804_main"."member_id"
  ) AS "a_6d628804"
    ON "p"."member_id" = "a_6d628804"."key_member_id"
  WHERE
    COALESCE("a_6d628804"."count_rental_id", 0) >= 2
)
SELECT
  "s_agg_6d628804"."member_id" AS "member_id"
FROM "s_agg_6d628804" AS "s_agg_6d628804"
