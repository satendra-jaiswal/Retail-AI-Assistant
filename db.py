import os
import csv
import ast

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')

def resolve_path(filename: str) -> str:
    # Try the data subdirectory first
    path_data = os.path.join(DATA_DIR, filename)
    if os.path.exists(path_data):
        return path_data
    # Fallback to base directory
    path_base = os.path.join(BASE_DIR, filename)
    if os.path.exists(path_base):
        return path_base
    return path_data # Default fallback

PRODUCTS_CSV = resolve_path('product_inventory.csv')
ORDERS_CSV = resolve_path('orders.csv')
POLICY_TXT = resolve_path('policy.txt')

def parse_bool(val: str) -> bool:
    return val.strip().lower() in ('true', '1', 'yes')

def load_products():
    products = []
    if not os.path.exists(PRODUCTS_CSV):
        # Programmatic warning for debug visibility
        print(f"[WARNING] Product inventory CSV not found at {PRODUCTS_CSV}")
        return products
        
    with open(PRODUCTS_CSV, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Parse sizes
            sizes = [s.strip() for s in row['sizes_available'].split('|') if s.strip()]
            
            # Parse stock per size safely
            stock_str = row['stock_per_size']
            try:
                stock_dict = ast.literal_eval(stock_str)
                # Ensure keys are strings and values are ints
                stock_dict = {str(k): int(v) for k, v in stock_dict.items()}
            except Exception:
                stock_dict = {}
                
            # Parse tags
            tags = [t.strip().lower() for t in row['tags'].split(',') if t.strip()]
            
            product = {
                'product_id': row['product_id'].strip(),
                'title': row['title'].strip(),
                'vendor': row['vendor'].strip(),
                'price': float(row['price']),
                'compare_at_price': float(row['compare_at_price']),
                'tags': tags,
                'sizes_available': sizes,
                'stock_per_size': stock_dict,
                'is_sale': parse_bool(row['is_sale']),
                'is_clearance': parse_bool(row['is_clearance']),
                'bestseller_score': int(row['bestseller_score'])
            }
            products.append(product)
    return products

def load_orders():
    orders = []
    if not os.path.exists(ORDERS_CSV):
        print(f"[WARNING] Orders CSV not found at {ORDERS_CSV}")
        return orders
        
    with open(ORDERS_CSV, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            order = {
                'order_id': row['order_id'].strip(),
                'order_date': row['order_date'].strip(),
                'product_id': row['product_id'].strip(),
                'size': row['size'].strip(),
                'price_paid': float(row['price_paid']),
                'customer_id': row['customer_id'].strip()
            }
            orders.append(order)
    return orders

def load_policy() -> str:
    if not os.path.exists(POLICY_TXT):
        print(f"[WARNING] Policy text not found at {POLICY_TXT}")
        return ""
    with open(POLICY_TXT, mode='r', encoding='utf-8') as f:
        return f.read()

# In-memory cache
_products_cache = None
_orders_cache = None

def get_products():
    global _products_cache
    if _products_cache is None:
        _products_cache = load_products()
    return _products_cache

def get_orders():
    global _orders_cache
    if _orders_cache is None:
        _orders_cache = load_orders()
    return _orders_cache

def get_product_by_id(product_id: str):
    products = get_products()
    for p in products:
        if p['product_id'].lower() == product_id.strip().lower():
            return p
    return None

def get_order_by_id(order_id: str):
    orders = get_orders()
    for o in orders:
        if o['order_id'].lower() == order_id.strip().lower():
            return o
    return None

if __name__ == "__main__":
    # Quick sanity check
    print(f"Loaded {len(get_products())} products.")
    print(f"Loaded {len(get_orders())} orders.")
    policy = load_policy()
    print(f"Policy loaded, length: {len(policy)} characters.")
    
    # Test lookup
    p = get_product_by_id("P0001")
    print("Product P0001:", p)
    o = get_order_by_id("O0001")
    print("Order O0001:", o)
