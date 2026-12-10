-- 2.4 по датчиках: одне середнє, мінімум, максимум і кількість точок на датчик за 15 хв
SELECT location, round(avg(celsius), 2) AS mean, round(min(celsius), 2) AS min, round(max(celsius), 2) AS max,
       count(*) AS points
FROM temperature
WHERE time >= now() - INTERVAL '15 minutes'
GROUP BY location ORDER BY location;
