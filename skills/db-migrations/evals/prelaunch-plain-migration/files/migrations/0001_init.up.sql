CREATE TABLE orders (
    id BIGSERIAL PRIMARY KEY,
    customer_phone TEXT NOT NULL,
    total_idr BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
