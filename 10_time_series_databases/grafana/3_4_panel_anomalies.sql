-- format: table
-- 3 Table «Аномалії (> 32°C)», нові зверху
SELECT time, location, round(celsius, 2) AS celsius
FROM temperature
WHERE celsius > 32 AND $__timeFilter(time)
ORDER BY time DESC LIMIT 20
