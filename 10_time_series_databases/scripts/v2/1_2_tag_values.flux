// 1.2 Значення тега user_id у measurement page_view (кожне значення — нові серії).
// Запуск: ./demo.sh flux 1_2_tag_values.flux
import "influxdata/influxdb/schema"

schema.measurementTagValues(
  bucket: "metrics",
  measurement: "page_view",
  tag: "user_id"
)
