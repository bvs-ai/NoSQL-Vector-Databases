// 4.2 Що лежить у metrics-1m для room-A: mean (і max — після 4.3) по хвилинах. Запуск: ./demo.sh flux 4_2_agg_room_a.flux
from(bucket: "metrics-1m")
  |> range(start: -10m)
  |> filter(fn: (r) => r._measurement == "temperature" and r.location == "room-A")
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> keep(columns: ["_time", "celsius_mean", "celsius_max"])
