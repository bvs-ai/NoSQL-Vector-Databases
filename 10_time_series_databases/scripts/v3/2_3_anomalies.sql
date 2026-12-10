-- 2.3 аномалії: скільки разів кожен датчик перевищив 32 °C за 30 хв, найвищий стрибок і коли був останній
SELECT location, count(*) AS anomalies, round(max(celsius), 2) AS max, max(time) AS last_seen
FROM temperature
WHERE celsius > 32 AND time >= now() - INTERVAL '30 minutes'
GROUP BY location ORDER BY anomalies DESC;
