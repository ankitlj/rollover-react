-- Seed for spread_baseline: Breeze 9:20 AM Dec-29 vs Jan-25 spreads, 10 sessions 30-Nov-2026..11-Dec-2026
-- Generated 2026-12-12 from spread_920_seed_10.csv (60 sessions reused from the 08-Dec study + 25 fresh).
-- Idempotent: ON CONFLICT DO NOTHING, so a re-run changes nothing and live captures are never overwritten.
-- The DELETE below retires the previous 25-Nov..08-Dec seed rows; rows with source='live' are never touched.

DELETE FROM spread_baseline WHERE source = 'seed';

CREATE TABLE IF NOT EXISTS spread_baseline (
    stock TEXT NOT NULL,
    session_date DATE NOT NULL,
    spread FLOAT NOT NULL,
    current_fut_ltp FLOAT,
    next_fut_ltp FLOAT,
    source TEXT NOT NULL DEFAULT 'live',
    captured_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (stock, session_date)
);


-- ADANIENSOL: 8 sessions
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENSOL', '2026-11-30', 2.1, 1368.0, 1370.1, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENSOL', '2026-12-01', 25.3, 1309.1, 1334.4, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENSOL', '2026-12-02', 14.1, 1364.8, 1378.9, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENSOL', '2026-12-03', 12.9, 1350.0, 1362.9, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENSOL', '2026-12-04', 7.2, 1363.4, 1370.6, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENSOL', '2026-12-07', 8.2, 1366.6, 1374.8, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENSOL', '2026-12-09', 13.1, 1348.2, 1361.3, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENSOL', '2026-12-10', 12.9, 1310.1, 1323.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;

-- ADANIENT: 10 sessions
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENT', '2026-11-30', 17.0, 2669.9, 2686.9, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENT', '2026-12-01', 10.2, 2665.0, 2675.2, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENT', '2026-12-02', 22.1, 2640.0, 2662.1, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENT', '2026-12-03', 17.3, 2620.5, 2637.8, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENT', '2026-12-04', 16.6, 2650.0, 2666.6, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENT', '2026-12-07', 18.6, 2632.6, 2651.2, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENT', '2026-12-08', 17.3, 2642.0, 2659.3, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENT', '2026-12-09', 22.4, 2575.2, 2597.6, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENT', '2026-12-10', 15.6, 2532.4, 2548.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIENT', '2026-12-11', 20.8, 2497.3, 2518.1, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;

-- ADANIGREEN: 10 sessions
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIGREEN', '2026-11-30', 4.9, 1325.1, 1330.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIGREEN', '2026-12-01', 9.2, 1268.5, 1277.7, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIGREEN', '2026-12-02', 7.4, 1232.6, 1240.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIGREEN', '2026-12-03', 7.6, 1227.3, 1234.9, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIGREEN', '2026-12-04', 6.4, 1234.8, 1241.2, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIGREEN', '2026-12-07', 7.0, 1223.0, 1230.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIGREEN', '2026-12-08', 11.2, 1217.0, 1228.2, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIGREEN', '2026-12-09', 8.8, 1207.0, 1215.8, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIGREEN', '2026-12-10', 9.6, 1191.4, 1201.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIGREEN', '2026-12-11', 7.5, 1172.5, 1180.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;

-- ADANIPORTS: 10 sessions
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPORTS', '2026-11-30', 12.1, 1919.4, 1931.5, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPORTS', '2026-12-01', 10.9, 1870.2, 1881.1, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPORTS', '2026-12-02', 12.4, 1888.3, 1900.7, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPORTS', '2026-12-03', 10.2, 1922.4, 1932.6, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPORTS', '2026-12-04', 10.6, 1938.2, 1948.8, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPORTS', '2026-12-07', 16.3, 1928.3, 1944.6, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPORTS', '2026-12-08', 13.3, 1931.6, 1944.9, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPORTS', '2026-12-09', 13.8, 1912.2, 1926.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPORTS', '2026-12-10', 15.5, 1900.3, 1915.8, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPORTS', '2026-12-11', 14.2, 1886.8, 1901.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;

-- ADANIPOWER: 10 sessions
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPOWER', '2026-11-30', 1.19, 206.75, 207.94, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPOWER', '2026-12-01', 1.02, 204.0, 205.02, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPOWER', '2026-12-02', 1.54, 202.44, 203.98, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPOWER', '2026-12-03', 0.67, 197.49, 198.16, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPOWER', '2026-12-04', 1.39, 200.61, 202.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPOWER', '2026-12-07', 0.91, 198.39, 199.3, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPOWER', '2026-12-08', 1.72, 192.02, 193.74, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPOWER', '2026-12-09', 0.95, 189.14, 190.09, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPOWER', '2026-12-10', 1.21, 189.39, 190.6, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ADANIPOWER', '2026-12-11', 1.43, 188.49, 189.92, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;

-- ASTRAL: 9 sessions
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ASTRAL', '2026-11-30', 11.2, 1271.8, 1283.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ASTRAL', '2026-12-01', 7.4, 1281.0, 1288.4, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ASTRAL', '2026-12-02', 9.7, 1264.3, 1274.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ASTRAL', '2026-12-03', 5.6, 1271.2, 1276.8, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ASTRAL', '2026-12-04', 10.2, 1245.0, 1255.2, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ASTRAL', '2026-12-07', 11.0, 1227.5, 1238.5, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ASTRAL', '2026-12-08', 8.8, 1244.2, 1253.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ASTRAL', '2026-12-09', 10.7, 1244.0, 1254.7, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('ASTRAL', '2026-12-11', 9.4, 1226.6, 1236.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;

-- CANBK: 10 sessions
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('CANBK', '2026-11-30', 0.77, 133.25, 134.02, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('CANBK', '2026-12-01', 0.82, 134.51, 135.33, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('CANBK', '2026-12-02', 0.83, 132.2, 133.03, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('CANBK', '2026-12-03', 0.99, 130.41, 131.4, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('CANBK', '2026-12-04', 1.22, 128.18, 129.4, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('CANBK', '2026-12-07', 0.7, 131.67, 132.37, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('CANBK', '2026-12-08', 1.09, 135.9, 136.99, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('CANBK', '2026-12-09', 0.95, 134.88, 135.83, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('CANBK', '2026-12-10', 1.14, 138.28, 139.42, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('CANBK', '2026-12-11', 0.73, 136.88, 137.61, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;

-- HINDALCO: 10 sessions
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('HINDALCO', '2026-11-30', 6.15, 922.05, 928.2, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('HINDALCO', '2026-12-01', 5.15, 924.85, 930.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('HINDALCO', '2026-12-02', 6.6, 922.4, 929.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('HINDALCO', '2026-12-03', 6.7, 927.05, 933.75, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('HINDALCO', '2026-12-04', 6.15, 912.75, 918.9, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('HINDALCO', '2026-12-07', 6.9, 923.2, 930.1, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('HINDALCO', '2026-12-08', 6.15, 928.85, 935.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('HINDALCO', '2026-12-09', 6.65, 932.35, 939.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('HINDALCO', '2026-12-10', 3.35, 931.3, 934.65, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('HINDALCO', '2026-12-11', 6.05, 900.95, 907.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;

-- JSWSTEEL: 8 sessions
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('JSWSTEEL', '2026-12-01', 7.5, 1350.9, 1358.4, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('JSWSTEEL', '2026-12-02', 7.7, 1338.2, 1345.9, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('JSWSTEEL', '2026-12-04', 14.1, 1316.5, 1330.6, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('JSWSTEEL', '2026-12-07', 9.4, 1321.5, 1330.9, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('JSWSTEEL', '2026-12-08', 9.3, 1352.7, 1362.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('JSWSTEEL', '2026-12-09', 10.0, 1355.0, 1365.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('JSWSTEEL', '2026-12-10', 10.0, 1346.0, 1356.0, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;
INSERT INTO spread_baseline (stock, session_date, spread, current_fut_ltp, next_fut_ltp, source) VALUES ('JSWSTEEL', '2026-12-11', 10.1, 1306.3, 1316.4, 'seed') ON CONFLICT (stock, session_date) DO NOTHING;

-- Verify after running:
SELECT stock, COUNT(*) AS sessions, ROUND(AVG(spread)::numeric, 2) AS avg_spread,
       MIN(session_date) AS first_session, MAX(session_date) AS last_session,
       COUNT(*) FILTER (WHERE source='seed') AS seed_rows,
       COUNT(*) FILTER (WHERE source='live') AS live_rows
FROM spread_baseline GROUP BY stock ORDER BY stock;

