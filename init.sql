CREATE TABLE customers (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    email       VARCHAR(150) UNIQUE NOT NULL,
    created_at  TIMESTAMP DEFAULT NOW(),
    deleted_at  TIMESTAMP DEFAULT NULL 
);

CREATE TABLE products (
    id          SERIAL PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    price       NUMERIC(10, 2) NOT NULL,
    deleted_at  TIMESTAMP DEFAULT NULL
);

CREATE TABLE orders (
    id           SERIAL PRIMARY KEY,
    customer_id  INT REFERENCES customers(id) ON DELETE CASCADE,
    status       VARCHAR(50) DEFAULT 'pending',
    created_at   TIMESTAMP DEFAULT NOW(),
    updated_at   TIMESTAMP DEFAULT NOW(),
    deleted_at   TIMESTAMP DEFAULT NULL
);

CREATE TABLE orders_products (
    order_id    INT REFERENCES orders(id) ON DELETE CASCADE,
    product_id  INT REFERENCES products(id) ON DELETE CASCADE,
    quantity    INT DEFAULT 1,
    PRIMARY KEY (order_id, product_id)
);

CREATE INDEX idx_orders_updated ON orders(updated_at);
CREATE INDEX idx_customers_sync ON customers(created_at) WHERE deleted_at IS NULL;



INSERT INTO customers (name, email, created_at)
SELECT 
    'Customer ' || i,
    'user' || i || '@example.com',
    NOW() - (random() * interval '365 days')
FROM generate_series(1, 10000) s(i);


INSERT INTO products (title, price)
SELECT 
    'Product ' || i,
    (random() * 10000 + 10)::numeric(10,2)
FROM generate_series(1, 1000) s(i);


INSERT INTO orders (customer_id, status, created_at, updated_at)
SELECT 
    floor(random() * 10000 + 1)::int,
    (ARRAY['pending', 'completed', 'shipped', 'cancelled'])[floor(random() * 4 + 1)],
    NOW() - (random() * interval '30 days'),
    NOW() - (random() * interval '1 day')
FROM generate_series(1, 500000) s(i);


INSERT INTO orders_products (order_id, product_id, quantity)
SELECT 
    i, 
    floor(random() * 1000 + 1)::int,
    floor(random() * 5 + 1)::int
FROM generate_series(1, 500000) s(i)
ON CONFLICT DO NOTHING;