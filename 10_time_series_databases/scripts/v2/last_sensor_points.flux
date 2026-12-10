// Бонус до 1.3: що саме зберіг sensor.py — останні 20 точок усіх датчиків разом.
// Запуск: ./demo.sh flux last_sensor_points.flux
from(bucket: "metrics")                                          // FROM temperature
  |> range(start: -5m)                                           // без range Flux не читає bucket
  |> filter(fn: (r) => r._measurement == "temperature"
                    and r._field == "celsius")                   // лише точки симулятора
  |> group()                                                     // усі серії (room-A/B/C) — в одну таблицю; без цього — по 20 на кімнату
  |> sort(columns: ["_time"], desc: true)                        // ORDER BY time DESC
  |> limit(n: 20)                                                // LIMIT 20
  |> keep(columns: ["_time", "location", "_value"])              // прибрати службові _start, _stop, _measurement, _field
