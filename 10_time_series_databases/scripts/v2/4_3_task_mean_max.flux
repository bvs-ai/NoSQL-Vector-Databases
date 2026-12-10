// 4.3 Task з mean і max: два потоки в одній задачі. Порядок важливий: aggregateWindow → group;
// якщо group() стоїть ДО aggregateWindow, агрегат відкидає _measurement і to() падає.
// Запуск: ./demo.sh task 4_3_task_mean_max.flux   (стара задача видаляється)
option task = {name: "downsample-mean-max", every: 1m, offset: 10s}

// mean
from(bucket: "metrics")
  |> range(start: -1m)
  |> filter(fn: (r) => r._measurement == "temperature"
                    and r._field == "celsius")
  |> aggregateWindow(every: 1m, fn: mean, createEmpty: false)
  |> group(columns: ["location"])
  |> set(key: "_field", value: "celsius_mean")
  |> to(bucket: "metrics-1m", org: "myorg")

// max — окремо, щоб піки не губилися
from(bucket: "metrics")
  |> range(start: -1m)
  |> filter(fn: (r) => r._measurement == "temperature"
                    and r._field == "celsius")
  |> aggregateWindow(every: 1m, fn: max, createEmpty: false)
  |> group(columns: ["location"])
  |> set(key: "_field", value: "celsius_max")
  |> to(bucket: "metrics-1m", org: "myorg")
