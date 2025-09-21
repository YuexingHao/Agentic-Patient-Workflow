-- Enable pgvector extension for similarity search
CREATE EXTENSION IF NOT EXISTS vector;

-- Example: create a sample table if needed (commented out)
-- CREATE TABLE IF NOT EXISTS embeddings (
--   id SERIAL PRIMARY KEY,
--   category TEXT NOT NULL,
--   content TEXT,
--   embedding VECTOR(768)
-- );

