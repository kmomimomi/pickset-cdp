-- デモ用の合成データ。DDL は tests/fixtures/duckdb/schema.sql を使う。
-- 日付と時刻は、すべて当日0時（CURRENT_DATE）からの相対で入れる。
-- 乱数の代わりに hash() を使い、起動のたびに同じデータを作る。

INSERT INTO warehouse.dim_prefecture (PREFECTURE_ID, PREFECTURE_NAME, REGION) VALUES
  ('P01', '北海道', '北海道'),
  ('P04', '宮城県', '東北'),
  ('P11', '埼玉県', '関東'),
  ('P13', '東京都', '関東'),
  ('P14', '神奈川県', '関東'),
  ('P23', '愛知県', '中部'),
  ('P27', '大阪府', '近畿'),
  ('P28', '兵庫県', '近畿'),
  ('P34', '広島県', '中国'),
  ('P40', '福岡県', '九州');

-- 会員の活動度。0: 休眠（古いレンタルだけ） 1: ライト 2: ミドル 3: ヘビー 4: 離反しかけ（直近30日だけ借りていない）
CREATE TEMP TABLE seed_members AS
SELECT
  i,
  'M' || lpad(i::VARCHAR, 7, '0') AS member_id,
  hash(i, 'activity') % 5 AS activity
FROM range(1, 2001) AS t(i);

INSERT INTO warehouse.dim_members (MEMBER_ID, AGE_GROUP, MEMBERSHIP_TIER, LAST_LOGIN_AT, ACCOUNT_CREATED_AT, PREFECTURE_ID)
SELECT
  member_id,
  ['20代', '30代', '40代', '50代', '60代'][(1 + hash(i, 'age') % 5)::INTEGER],
  CASE
    WHEN hash(i, 'tier') % 10 < 2 THEN 'GOLD'
    WHEN hash(i, 'tier') % 10 < 6 THEN 'SILVER'
    WHEN hash(i, 'tier') % 10 < 9 THEN 'BRONZE'
    ELSE ''
  END,
  CASE
    WHEN hash(i, 'login') % 25 = 0 THEN NULL
    WHEN activity = 0 THEN (CURRENT_DATE::TIMESTAMP - to_days(120 + (hash(i, 'login') % 400)::INTEGER))
    WHEN activity = 4 THEN (CURRENT_DATE::TIMESTAMP - to_days(20 + (hash(i, 'login') % 60)::INTEGER))
    ELSE (CURRENT_DATE::TIMESTAMP - to_hours((hash(i, 'login') % (24 * 45))::INTEGER))
  END,
  CURRENT_DATE::TIMESTAMPTZ - to_days(400 + (hash(i, 'created') % 1500)::INTEGER),
  ['P01', 'P04', 'P11', 'P13', 'P13', 'P13', 'P14', 'P14', 'P23', 'P27', 'P27', 'P28', 'P34', 'P40'][(1 + hash(i, 'pref') % 14)::INTEGER]
FROM seed_members;

INSERT INTO warehouse.dim_titles (TITLE_ID, NAME, CATEGORY)
SELECT
  'T' || lpad(j::VARCHAR, 3, '0'),
  ['銀河', '夜明け', '海辺', '迷宮', '約束', '疾風', '雪国', '影', '星屑', '旅路'][1 + j % 10]
    || 'の' || ['物語', '記憶', '決戦', '恋', '秘密', '冒険'][1 + (j // 10) % 6],
  ['アクション', 'ドラマ', 'アニメ', 'ホラー', 'コメディ', 'ドキュメンタリー'][(1 + hash(j, 'category') % 6)::INTEGER]
FROM range(1, 61) AS t(j);

-- 価格は180日前に改定した。改定前と改定後で行を分ける。
INSERT INTO warehouse.dim_titles_history (TITLE_ID, RENTAL_PRICE, VALID_FROM, VALID_TO)
SELECT TITLE_ID, 300 + (hash(TITLE_ID, 'old') % 3)::INTEGER * 50, DATE '2000-01-01', CURRENT_DATE - 180
FROM warehouse.dim_titles
UNION ALL
SELECT TITLE_ID, 350 + (hash(TITLE_ID, 'new') % 4)::INTEGER * 50, CURRENT_DATE - 180, DATE '9999-12-31'
FROM warehouse.dim_titles;

CREATE TEMP TABLE seed_rentals AS
SELECT
  m.member_id,
  m.i,
  k,
  'R' || lpad(m.i::VARCHAR, 7, '0') || '-' || lpad(k::VARCHAR, 3, '0') AS rental_id,
  CURRENT_DATE - (CASE m.activity
    WHEN 0 THEN 200 + hash(m.i, k, 'day') % 500
    WHEN 1 THEN hash(m.i, k, 'day') % 365
    WHEN 2 THEN hash(m.i, k, 'day') % 365
    WHEN 3 THEN hash(m.i, k, 'day') % 365
    ELSE 31 + hash(m.i, k, 'day') % 330
  END)::INTEGER AS rental_date,
  (hash(m.i, k, 'return') % 14)::INTEGER AS return_after,
  (hash(m.i, k, 'items') % 4)::INTEGER AS items
FROM seed_members AS m,
  range(0, CASE m.activity WHEN 0 THEN 3 WHEN 1 THEN 4 WHEN 2 THEN 12 WHEN 3 THEN 40 ELSE 25 END) AS r(k);

INSERT INTO warehouse.fact_rental_progress (MEMBER_ID, RENTAL_ID, RENTAL_DATE, RETURN_DATE, DUE_DATE, TITLE, DVD_BLURAY_ITEMS)
SELECT
  member_id,
  rental_id,
  rental_date,
  CASE WHEN rental_date + return_after > CURRENT_DATE THEN NULL ELSE rental_date + return_after END,
  rental_date + 7,
  (SELECT NAME FROM warehouse.dim_titles WHERE TITLE_ID = 'T' || lpad((1 + hash(i, k, 'title1') % 60)::VARCHAR, 3, '0')),
  items
FROM seed_rentals;

-- 明細は1レンタルあたり1〜3行。
INSERT INTO warehouse.fact_rental_lines (LINE_ID, RENTAL_ID, TITLE_ID, RENTAL_DATE)
SELECT
  r.rental_id || '-' || n,
  r.rental_id,
  'T' || lpad((1 + hash(r.i, r.k, n, 'title') % 60)::VARCHAR, 3, '0'),
  r.rental_date
FROM seed_rentals AS r, range(1, 2 + (hash(r.i, r.k, 'lines') % 3)::INTEGER) AS l(n);

INSERT INTO warehouse.fact_rental_line_events (EVENT_ID, LINE_ID, EVENT_TYPE, EVENT_AT)
SELECT
  l.LINE_ID || '-RENTED',
  l.LINE_ID,
  'RENTED',
  l.RENTAL_DATE::TIMESTAMP + to_hours((10 + hash(l.LINE_ID, 'h') % 10)::INTEGER)
FROM warehouse.fact_rental_lines AS l
UNION ALL
SELECT
  l.LINE_ID || '-RETURNED',
  l.LINE_ID,
  'RETURNED',
  p.RETURN_DATE::TIMESTAMP + to_hours((10 + hash(l.LINE_ID, 'h2') % 10)::INTEGER)
FROM warehouse.fact_rental_lines AS l
JOIN warehouse.fact_rental_progress AS p ON p.RENTAL_ID = l.RENTAL_ID
WHERE p.RETURN_DATE IS NOT NULL;

-- 配送は約半数のレンタルにある。
INSERT INTO warehouse.fact_rental_shipments (SHIPMENT_ID, RENTAL_ID, STATUS, SHIPPED_AT)
SELECT
  'S' || substr(rental_id, 2),
  rental_id,
  CASE WHEN rental_date >= CURRENT_DATE - 2 THEN 'IN_TRANSIT' ELSE 'DELIVERED' END,
  rental_date::TIMESTAMP + to_hours(9)
FROM seed_rentals
WHERE hash(i, k, 'ship') % 2 = 0;

INSERT INTO warehouse.fact_payments (PAYMENT_ID, MEMBER_ID, PAYMENT_DATE, AMOUNT)
SELECT
  'PAY' || substr(rental_id, 2),
  member_id,
  rental_date,
  300 + items * 200 + (hash(i, k, 'amount') % 5)::INTEGER * 100
FROM seed_rentals;
