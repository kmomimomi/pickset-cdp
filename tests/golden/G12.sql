WITH "s_agg_b273afee" AS (
  SELECT
    "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_b273afee_main"."member_id" AS "key_member_id",
      COUNT("s_agg_b273afee_main"."rental_id") AS "count_rental_id"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_b273afee_main"
    WHERE
      "s_agg_b273afee_main"."return_date" > "s_agg_b273afee_main"."due_date"
      AND NOT (
        "s_agg_b273afee_main"."title" ILIKE '%DVD%'
      )
    GROUP BY
      "s_agg_b273afee_main"."member_id"
  ) AS "a_b273afee"
    ON "p"."member_id" = "a_b273afee"."key_member_id"
  WHERE
    COALESCE("a_b273afee"."count_rental_id", 0) >= 1
)
SELECT
  "s_agg_b273afee"."member_id" AS "member_id"
FROM "s_agg_b273afee" AS "s_agg_b273afee"
