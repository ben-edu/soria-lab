CREATE TABLE IF NOT EXISTS commandes (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id text NOT NULL,
    quantity integer NOT NULL,
    total_cents integer NOT NULL
);
