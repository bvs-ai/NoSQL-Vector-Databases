// 4.1 Task: щохвилини середнє → bucket metrics-1m. У UI (Tasks → Create Task) ім'я, every й offset —
// поля форми; з CLI їх задає рядок option task. Запуск: ./demo.sh task 4_1_task_mean.flux
option task = {name: "downsample-mean", every: 1m, offset: 10s}

from(bucket: "metrics")
  |> range(start: -1m)
  |> filter(fn: (r) => r._measurement == "temperature" and r._field == "celsius")
  |> aggregateWindow(every: 1m, fn: mean, createEmpty: false)
  |> group(columns: ["location"])
  |> set(key: "_field", value: "celsius_mean")
  |> to(bucket: "metrics-1m", org: "myorg")
