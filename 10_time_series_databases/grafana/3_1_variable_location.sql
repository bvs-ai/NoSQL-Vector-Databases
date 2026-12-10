-- format: table
-- 3 Змінна дашборду location: список значень тега (Flux: schema.tagValues(tag: "location"))
SELECT DISTINCT location FROM temperature
WHERE $__timeFilter(time) AND location IS NOT NULL
ORDER BY 1
