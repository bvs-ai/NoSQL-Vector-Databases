// 4.2 Сирі дані room-A за 5 хв стисло: скільки точок, максимум, середнє. Запуск: ./demo.sh flux 4_2_raw_room_a.flux
data = from(bucket: "metrics")
  |> range(start: -5m)
  |> filter(fn: (r) => r._measurement == "temperature"
                    and r.location == "room-A"
                    and r._field == "celsius")

union(tables: [
  data |> count() |> map(fn: (r) => ({stat: "points", value: float(v: r._value)})),
  data |> max()   |> map(fn: (r) => ({stat: "max",    value: r._value})),
  data |> mean()  |> map(fn: (r) => ({stat: "mean",   value: r._value})),
])
