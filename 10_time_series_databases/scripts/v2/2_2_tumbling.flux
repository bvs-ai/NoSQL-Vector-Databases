// Бонус до 2.2 (Flux-версія; основне — v3/2_2_tumbling.sql). tumbling: вікна по 1 хв, що не перекриваються; room-A — те саме, що v3/2_2_tumbling.sql
// Запуск: ./demo.sh flux 2_2_tumbling.flux        (праворуч — відповідна частина SQL)
// Tumbling = aggregateWindow БЕЗ period: тоді period = every, вікна йдуть встик.
import "date"

data = from(bucket: "metrics")
  |> range(start: date.truncate(t: -6m, unit: 1m))              // time >= now() - 6 хв, вирівняно на хвилину
  |> filter(fn: (r) => r._measurement == "temperature"           // FROM temperature
                    and r._field == "celsius"
                    and r.location == "room-A")                  // WHERE location = 'room-A'

mean_1m = data                                                   // avg(celsius) ...
  |> aggregateWindow(every: 1m, fn: mean, createEmpty: false,    // GROUP BY date_bin(INTERVAL '1 minute', time)
                     timeSrc: "_start")                          // мітка — ПОЧАТОК вікна, як у date_bin
  |> set(key: "_field", value: "mean_1m")

max_1m = data                                                    // max(celsius) — те саме вікно, інша функція
  |> aggregateWindow(every: 1m, fn: max, createEmpty: false, timeSrc: "_start")
  |> set(key: "_field", value: "max_1m")

union(tables: [mean_1m, max_1m])                                 // два потоки → один
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")    // mean_1m і max_1m — поруч
  |> keep(columns: ["_time", "mean_1m", "max_1m"])
  |> sort(columns: ["_time"])                                    // ORDER BY window_start
