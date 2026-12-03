// Повне очищення: усі вузли й зв'язки, індекси та обмеження, які створює демо.
MATCH (n) DETACH DELETE n;
DROP INDEX person_name_idx IF EXISTS;
DROP INDEX person_city_idx IF EXISTS;
DROP CONSTRAINT person_email_unique IF EXISTS;
