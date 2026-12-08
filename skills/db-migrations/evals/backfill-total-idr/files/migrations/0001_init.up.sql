CREATE TABLE orders (
    id          bigserial PRIMARY KEY,
    customer    text          NOT NULL,
    total       numeric(14,2) NOT NULL,
    created_at  timestamptz   NOT NULL DEFAULT now()
);
