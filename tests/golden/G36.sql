WITH "s_agg_00d8e10f" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_00d8e10f_main"."member_id" AS "key_member_id",
      COUNT("s_agg_00d8e10f_main"."rental_id") AS "count_rental_id"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_00d8e10f_main"
    WHERE
      EXISTS(
        SELECT
          1 AS "1"
        FROM "warehouse"."fact_rental_lines" AS "fact_rental_lines_90d644da"
        WHERE
          "fact_rental_lines_90d644da"."rental_id" = "s_agg_00d8e10f_main"."rental_id"
          AND EXISTS(
            SELECT
              1 AS "1"
            FROM "warehouse"."fact_rental_line_events" AS "fact_rental_line_events_3489d0f1"
            WHERE
              "fact_rental_line_events_3489d0f1"."line_id" = "fact_rental_lines_90d644da"."line_id"
              AND "fact_rental_line_events_3489d0f1"."event_type" = 'DAMAGED'
          )
      )
    GROUP BY
      "s_agg_00d8e10f_main"."member_id"
  ) AS "a_00d8e10f"
    ON "p"."member_id" = "a_00d8e10f"."key_member_id"
  WHERE
    COALESCE("a_00d8e10f"."count_rental_id", 0) >= 3
)
SELECT
  "s_agg_00d8e10f"."member_id" AS "member_id"
FROM "s_agg_00d8e10f" AS "s_agg_00d8e10f"
