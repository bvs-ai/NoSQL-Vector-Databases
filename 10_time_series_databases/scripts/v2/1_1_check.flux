// 1.1 Що збереглося з трьох рядків cpu? Запуск: ./demo.sh flux 1_1_check.flux
//
// Як InfluxDB 2 зберігає рядок Line Protocol: кожне поле — окремий ряд, ключ у TSM-файлі = серія + поле.
//   cpu,host=web-01,region=eu-west usage_percent=78.1,load=2.1
//   → cpu,host=web-01,region=eu-west#!~#load           → [(14:41:48, 2.1)]
//   → cpu,host=web-01,region=eu-west#!~#usage_percent  → [(14:41:48, 78.1)]
// Тому без pivot запит повертає окрему таблицю на кожне поле кожного хоста (2 × 2 = 4),
// а pivot збирає поля одного моменту часу назад в один рядок.

from(bucket: "metrics")
  |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "cpu")
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")   // поля → колонки
  |> drop(columns: ["_start", "_stop", "_measurement"])                       // службові колонки
  |> group()                                                                  // таблиці хостів → одна
  |> sort(columns: ["host"])