CREATE TABLE orders (
    id              bigserial PRIMARY KEY,
    customer_name   text        NOT NULL,
    customer_phone  text        NOT NULL,
    total_idr       bigint      NOT NULL,
    created_at      timestamptz NOT NULL DEFAULT now()
);
