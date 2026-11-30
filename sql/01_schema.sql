DROP TABLE IF EXISTS prescribing_raw;
CREATE TABLE prescribing_raw (
 source_month TEXT NOT NULL, practice_code TEXT NOT NULL, practice_name TEXT,
 icb_code TEXT NOT NULL, icb_name TEXT, chemical TEXT NOT NULL,
 chemical_source_name TEXT, chemical_code TEXT, product_key TEXT NOT NULL,
 presentation_code TEXT, presentation_name TEXT, snomed_code TEXT,
 quantity_per_item REAL, items REAL NOT NULL, total_quantity REAL NOT NULL,
 nic REAL NOT NULL, actual_cost REAL NOT NULL, unidentified TEXT
);
CREATE INDEX idx_month_product ON prescribing_raw(source_month, product_key);
CREATE INDEX idx_practice ON prescribing_raw(practice_code, source_month);
