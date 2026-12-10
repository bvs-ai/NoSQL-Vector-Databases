-- format: time_series
-- 3 Time series «Температура». Grafana підставляє макроси:
--   $__timeFilter(time)    → time >= '<від>' AND time <= '<до>'           (Flux: range(start: v.timeRangeStart, stop: v.timeRangeStop))
--   $__dateBin(time)       → date_bin(interval '<$__interval>', time, …)   (Flux: aggregateWindow(every: v.windowPeriod))
--   ${location:singlequote} → 'room-A','room-B','room-C' (змінна; All = усі значення)
-- location у SELECT обов'язковий: без нього точки всіх датчиків злипаються в одну лінію.
SELECT $__dateBin(time) AS time, location, avg(celsius) AS mean
FROM temperature
WHERE $__timeFilter(time) AND location IN (${location:singlequote})
GROUP BY 1, 2 ORDER BY 1
