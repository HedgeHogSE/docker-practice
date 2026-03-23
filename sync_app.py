import os
import time
import psycopg2
from psycopg2.extras import RealDictCursor
from pymongo import MongoClient, UpdateOne
from datetime import datetime

PG_DSN = f"host={os.getenv('PG_HOST')} dbname={os.getenv('PG_DB')} user={os.getenv('PG_USER')} password={os.getenv('PG_PASSWORD')}"
MONGO_URI = f"mongodb://{os.getenv('MONGO_USER')}:{os.getenv('MONGO_PASSWORD')}@{os.getenv('MONGO_HOST')}:27017/"

def get_data_from_pg(last_sync):
    conn = psycopg2.connect(PG_DSN)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    query = """
    SELECT 
        c.id as customer_id, 
        c.name, 
        c.email,
        c.deleted_at as customer_deleted,
        o.id as order_id, 
        o.status, 
        o.created_at as placed_at, 
        o.updated_at, 
        o.deleted_at as order_deleted,
        p.title as product_name, 
        p.price, 
        p.deleted_at as product_deleted,
        op.quantity
    FROM customers c
    JOIN orders o ON c.id = o.customer_id
    LEFT JOIN orders_products op ON o.id = op.order_id
    LEFT JOIN products p ON op.product_id = p.id
    WHERE o.updated_at > %s OR c.created_at > %s
    ORDER BY c.id;
    """
    cur.execute(query, (last_sync, last_sync))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def transform_and_load(rows):
    if not rows:
        return

    client = MongoClient(MONGO_URI)
    db = client['analytics_db']
    collection = db['customers']


    customers_map = {}
    for row in rows:
        email = row['email']
        if email not in customers_map:
            customers_map[email] = {
                "postgres_id": row['customer_id'],
                "name": row['name'],
                "email": email,
                "synced_at": datetime.utcnow(),
                "deleted_at": row['customer_deleted'],
                "is_deleted": row['customer_deleted'] is not None,
                "orders": {} 
            }
        
        
        if row['order_id']:
            oid = row['order_id']
            if oid not in customers_map[email]["orders"]:
                customers_map[email]["orders"][oid] = {
                    "order_id": oid,
                    "status": row['status'],
                    "placed_at": row['placed_at'],
                    "deleted_at": row['order_deleted'],
                    "is_deleted": row['order_deleted'] is not None,
                    "items": []
                }
            
            
            if row['product_name']:
                customers_map[email]["orders"][oid]["items"].append({
                    "product": row['product_name'],
                    "price": float(row['price']),
                    "qty": row['quantity'],
                    "deleted_at": row['product_deleted'],
                    "is_deleted": row['product_deleted'] is not None
                })


    operations = []
    for email, data in customers_map.items():
        
        data["orders"] = list(data["orders"].values())
        operations.append(
            UpdateOne({"email": email}, {"$set": data}, upsert=True)
        )

    if operations:
        result = collection.bulk_write(operations)
        print(f"Synced {result.upserted_count + result.modified_count} documents to MongoDB")

    client.close()

def get_last_sync_time():
    try:
        client = MongoClient(MONGO_URI)
        db = client['analytics_db']

        db.customers.createIndex({ "synced_at": -1 })

        last_record = db['customers'].find_one(
            sort=[("synced_at", -1)]
        )
        client.close()
        return last_record['synced_at'] if last_record else datetime(1970, 1, 1)
    except Exception:
        return datetime(1970, 1, 1)

def main():

    last_sync = get_last_sync_time()

    try:
        rows = get_data_from_pg(last_sync)
        if rows:
            transform_and_load(rows)
        else:
            print("No new changes found.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()