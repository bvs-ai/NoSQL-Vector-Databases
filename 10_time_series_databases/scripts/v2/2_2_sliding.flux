// Бонус до 2.2 (Flux-версія; основне — v3/2_2_sliding.sql). sliding: кожні 30 с — середнє за попередні 3 хв (вікна перекриваються); room-A
// Запуск: ./demo.sh flux 2_2_sliding.flux
// Аналог v3/2_2_sliding.sql, але там OVER (… RANGE 3 min PRECEDING) дає значення в КОЖНІЙ точці (кожні 2 с),
// а тут — одне значення на крок вікна (кожні 30 с). Мітка _time — КІНЕЦЬ вікна.
// timedMovingAverage = aggregateWindow(every: 30s, period: 3m, fn: mean)
from(bucket: "metrics")
  |> range(start: -15m)                                          // time >= now() - INTERVAL '15 minutes'
  |> filter(fn: (r) => r._measurement == "temperature"
                    and r._field == "celsius"
                    and r.location == "room-A")                  // WHERE location = 'room-A'
  |> timedMovingAverage(every: 30s, period: 3m)                 // крок 30 с < довжина 3 хв → sliding
  |> filter(fn: (r) => r._time < r._stop)                        // відкинути незакінчені вікна в кінці (мітка = now())
  |> keep(columns: ["_time", "_value"])
  |> sort(columns: ["_time"], desc: true)                        // ORDER BY time DESC
  |> limit(n: 8)                                                 // LIMIT 8
