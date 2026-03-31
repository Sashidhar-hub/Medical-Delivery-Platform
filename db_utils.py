import sqlite3
import hashlib
from database import DB_NAME
from geopy.distance import geodesic

def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def create_user(name, phone, email, password, role):
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (name, phone, email, password, role) VALUES (?, ?, ?, ?, ?)",
                  (name, phone, email, hash_password(password), role))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def authenticate_user(email, password):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE email=? AND password=?", (email, hash_password(password)))
    user = c.fetchone()
    conn.close()
    return dict(user) if user else None

def get_user_by_id(user_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE id=?", (user_id,))
    user = c.fetchone()
    conn.close()
    return dict(user) if user else None

def add_address(user_id, street, area, state, pincode, landmark, lat, lng, is_default=0):
    conn = get_connection()
    c = conn.cursor()
    if is_default:
        c.execute("UPDATE addresses SET is_default=0 WHERE user_id=?", (user_id,))
    c.execute("""INSERT INTO addresses (user_id, street, area, state, pincode, landmark, lat, lng, is_default)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
              (user_id, street, area, state, pincode, landmark, lat, lng, is_default))
    addr_id = c.lastrowid
    conn.commit()
    conn.close()
    return addr_id

def get_user_addresses(user_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM addresses WHERE user_id=? ORDER BY is_default DESC", (user_id,))
    addresses = [dict(row) for row in c.fetchall()]
    conn.close()
    return addresses

def get_address_by_id(address_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM addresses WHERE id=?", (address_id,))
    address = c.fetchone()
    conn.close()
    return dict(address) if address else None

def add_shop(owner_id, name, address_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("INSERT INTO shops (owner_id, name, address_id) VALUES (?, ?, ?)", (owner_id, name, address_id))
    shop_id = c.lastrowid
    conn.commit()
    conn.close()
    return shop_id

def get_shop_by_owner(owner_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM shops WHERE owner_id=?", (owner_id,))
    shop = c.fetchone()
    conn.close()
    return dict(shop) if shop else None

def add_medicine(shop_id, name, stock_status, price):
    conn = get_connection()
    c = conn.cursor()
    c.execute("INSERT INTO medicines (shop_id, name, stock_status, price) VALUES (?, ?, ?, ?)",
              (shop_id, name, stock_status, price))
    conn.commit()
    conn.close()

def update_medicine_stock(medicine_id, stock_status):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE medicines SET stock_status=? WHERE id=?", (stock_status, medicine_id))
    conn.commit()
    conn.close()

def get_shop_medicines(shop_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM medicines WHERE shop_id=?", (shop_id,))
    meds = [dict(row) for row in c.fetchall()]
    conn.close()
    return meds

def search_medicines(query, target_lat, target_lng):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT m.id as med_id, m.name as med_name, m.stock_status, m.price,
               s.id as shop_id, s.name as shop_name, s.verified,
               a.lat, a.lng
        FROM medicines m
        JOIN shops s ON m.shop_id = s.id
        JOIN addresses a ON s.address_id = a.id
        WHERE m.name LIKE ?
    """, (f'%{query}%',))
    
    results = [dict(row) for row in c.fetchall()]
    conn.close()
    
    nearby = []
    for r in results:
        dist = geodesic((target_lat, target_lng), (r['lat'], r['lng'])).km
        if dist <= 5:
            r['distance'] = round(dist, 2)
            nearby.append(r)
            
    nearby.sort(key=lambda x: x['distance'])
    return nearby

def create_order(customer_id, shop_id, address_id, total_amount, items):
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("""INSERT INTO orders (customer_id, shop_id, address_id, status, total_amount)
                     VALUES (?, ?, ?, 'PENDING', ?)""",
                  (customer_id, shop_id, address_id, total_amount))
        order_id = c.lastrowid
        
        for item in items: 
            c.execute("""INSERT INTO order_items (order_id, medicine_id, quantity, price)
                         VALUES (?, ?, ?, ?)""",
                      (order_id, item['medicine_id'], item['quantity'], item['price']))
        conn.commit()
        return order_id
    except Exception as e:
        conn.rollback()
        print(f"Error creating order: {e}")
        return None
    finally:
        conn.close()

def get_orders_by_customer(customer_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM orders WHERE customer_id=? ORDER BY created_at DESC", (customer_id,))
    orders = [dict(row) for row in c.fetchall()]
    conn.close()
    return orders

def get_orders_by_shop(shop_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM orders WHERE shop_id=? ORDER BY created_at DESC", (shop_id,))
    orders = [dict(row) for row in c.fetchall()]
    conn.close()
    return orders

def get_available_orders_for_delivery():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM orders WHERE status='ACCEPTED' AND delivery_id IS NULL ORDER BY created_at DESC")
    orders = [dict(row) for row in c.fetchall()]
    conn.close()
    return orders

def assign_delivery(order_id, delivery_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE orders SET delivery_id=?, status='OUT_FOR_DELIVERY' WHERE id=?", (delivery_id, order_id))
    conn.commit()
    conn.close()

def update_order_status(order_id, status):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
    conn.commit()
    conn.close()

def get_order_details(order_id):
    conn = get_connection()
    c = conn.cursor()
    
    c.execute("SELECT * FROM orders WHERE id=?", (order_id,))
    order = c.fetchone()
    if not order:
        return None
    order_data = dict(order)
    
    c.execute("""SELECT oi.*, m.name as medicine_name 
                 FROM order_items oi 
                 JOIN medicines m ON oi.medicine_id = m.id 
                 WHERE oi.order_id=?""", (order_id,))
    items = [dict(row) for row in c.fetchall()]
    order_data['items'] = items
    
    conn.close()
    return order_data

def get_all_users():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name, email, phone, role FROM users")
    users = [dict(row) for row in c.fetchall()]
    conn.close()
    return users

def get_all_shops():
    conn = get_connection()
    c = conn.cursor()
    c.execute("""SELECT s.id, s.name, s.verified, u.name as owner_name, a.street, a.lat, a.lng
                 FROM shops s
                 JOIN users u ON s.owner_id = u.id
                 JOIN addresses a ON s.address_id = a.id""")
    shops = [dict(row) for row in c.fetchall()]
    conn.close()
    return shops

def toggle_shop_verification(shop_id, verified):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE shops SET verified=? WHERE id=?", (verified, shop_id))
    conn.commit()
    conn.close()
