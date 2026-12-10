-- 2.2 sliding: у кожній точці — середнє за попередні 3 хв (віконна функція OVER … RANGE); room-A
SELECT time, round(celsius, 2) AS raw,
       round(avg(celsius) OVER (ORDER BY time
             RANGE BETWEEN INTERVAL '3 minutes' PRECEDING AND CURRENT ROW), 2) AS sliding_3m
FROM temperature
WHERE location = 'room-A' AND time >= now() - INTERVAL '15 minutes'
ORDER BY time DESC LIMIT 8;
