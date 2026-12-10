// 2.1 room-A: mean і max по 30 с поруч + скільки точок у вікні — ті самі кроки, що в v3/2_1_mean_vs_max.sql.
// Запуск: ./demo.sh flux 2_1_mean_vs_max.flux        (праворуч — відповідна частина SQL)
// У файлі два запити: спершу простий (лише max), потім універсальний. У кожного свій yield(name: …).
import "math"                                                    // import — завжди на початку файлу

// ── 1. Простий варіант: лише max ────────────────────────────────────────────────────────

// from(bucket: "metrics")                                          // FROM temperature
//   |> range(start: -5m)                                           // WHERE time >= now() - INTERVAL '5 minutes'
//   |> filter(fn: (r) => r._measurement == "temperature"
//                     and r._field == "celsius"
//                     and r.location == "room-A")                  //   AND location = 'room-A'
//   |> aggregateWindow(every: 30s, fn: max, createEmpty: false)    // max(celsius) … GROUP BY вікно 30 с
//   |> drop(columns: ["_start", "_stop", "_measurement"])          // службові колонки
//   |> yield(name: "max")


// ── 2. Універсальний варіант: mean, max і count поруч ───────────────────────────────────
data = from(bucket: "metrics")                                   // FROM temperature — спільна частина для всіх агрегатів
  |> range(start: -5m)                                           // WHERE time >= now() - INTERVAL '5 minutes'
  |> filter(fn: (r) => r._measurement == "temperature"
                    and r._field == "celsius"
                    and r.location == "room-A")                  //   AND location = 'room-A'

win = (fn, name) => data                                         // GROUP BY date_bin(INTERVAL '30 seconds', time)
  |> aggregateWindow(every: 30s, fn: fn, createEmpty: false,
                     timeSrc: "_start")                          // мітка — ПОЧАТОК вікна, як у date_bin (типово — кінець)
  |> toFloat()
  |> set(key: "_field", value: name)

union(tables: [win(fn: mean, name: "mean"), win(fn: max, name: "max"), win(fn: count, name: "points")])
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")    // avg(…), max(…), count(*) — поруч
  |> map(fn: (r) => ({window_start: r._time,
                      mean: math.round(x: r.mean * 100.0) / 100.0,              // round(avg(celsius), 2)
                      max: math.round(x: r.max * 100.0) / 100.0,                // round(max(celsius), 2)
                      points: int(v: r.points)}))                               // count(*)
  |> sort(columns: ["window_start"])                             // ORDER BY window_start
  |> yield(name: "mean_max_points")
