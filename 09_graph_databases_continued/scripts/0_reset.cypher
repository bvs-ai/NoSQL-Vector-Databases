// Повне очищення: вузли й зв'язки, індекси, тригери (старий API) і проекції GDS.
// Тригери, встановлені через apoc.trigger.install, ./demo.sh reset прибирає окремою командою в базі system.
// Запуск: ./demo.sh reset
CALL apoc.trigger.removeAll();
CALL gds.graph.list() YIELD graphName CALL gds.graph.drop(graphName) YIELD graphName AS dropped RETURN count(*) AS projections_dropped;
CALL apoc.periodic.iterate('MATCH (n) RETURN n', 'DETACH DELETE n', {batchSize: 5000}) YIELD total RETURN total AS nodes_deleted;
DROP INDEX user_country_idx IF EXISTS;
DROP INDEX user_name_idx IF EXISTS;
