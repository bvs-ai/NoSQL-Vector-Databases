-- 2.2 tumbling: вікна по 1 хв, що не перекриваються; room-A
SELECT date_bin(INTERVAL '1 minute', time) AS window_start,
       round(avg(celsius), 2) AS mean_1m, round(max(celsius), 2) AS max_1m
FROM temperature
WHERE location = 'room-A' AND time >= now() - INTERVAL '6 minutes'
GROUP BY window_start ORDER BY window_start;
