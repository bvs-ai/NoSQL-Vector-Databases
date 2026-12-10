// 1.2 Кардинальність — кількість СЕРІЙ в індексі (measurement + набір тегів), а не значень одного тега.
// Запуск: ./demo.sh flux 1_2_series_count.flux
import "influxdata/influxdb"

influxdb.cardinality(
  bucket: "metrics",
  start: -1h,
  predicate: (r) => r._measurement == "page_view"
)
