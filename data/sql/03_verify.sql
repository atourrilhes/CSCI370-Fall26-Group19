SET search_path TO nfl, public;
-- Tables created in the project schema.
SELECT table_name FROM information_schema.tables WHERE table_schema='nfl' AND table_type='BASE TABLE' ORDER BY table_name;
-- Schema/columns for every table.
SELECT table_name, ordinal_position, column_name, data_type, is_nullable
FROM information_schema.columns WHERE table_schema='nfl' AND table_name IN (SELECT table_name FROM information_schema.tables WHERE table_schema='nfl' AND table_type='BASE TABLE') ORDER BY table_name, ordinal_position;
-- Row count for every table.
SELECT table_name, (xpath('/table/row/c/text()', query_to_xml(format('SELECT count(*) AS c FROM nfl.%I', table_name), true, false, '')))[1]::text::bigint AS row_count
FROM information_schema.tables WHERE table_schema='nfl' AND table_type='BASE TABLE' ORDER BY table_name;
