-- format: table
-- 3 Stat «Максимум за останню хвилину». У результаті немає колонки time → формат Table
-- (з форматом Time series Grafana відповідає «no time column found»).
SELECT location, max(celsius) AS max
FROM temperature
WHERE time >= now() - INTERVAL '1 minute' AND location IS NOT NULL
GROUP BY location ORDER BY location
