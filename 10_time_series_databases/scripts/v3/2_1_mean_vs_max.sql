-- 2.1 room-A: mean і max по 30 с поруч + скільки точок у вікні
SELECT date_bin(INTERVAL '30 seconds', time) AS window_start,
       round(avg(celsius), 2) AS mean, round(max(celsius), 2) AS max, count(*) AS points
FROM temperature
WHERE location = 'room-A' AND time >= now() - INTERVAL '5 minutes'
GROUP BY window_start ORDER BY window_start;
