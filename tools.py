import db
from datetime import datetime
import json

def search_products(
    filters: dict = None,
    query: str = None, 
    size: str = None, 
    max_price: float = None, 
    is_sale: bool = None, 
    is_clearance: bool = None, 
    vendor: str = None, 
    tags: str = None
) -> str:
    """
    Search product inventory using filters and return matching products.
    Matches are prioritized with sale items first and then sorted by bestseller_score (highest first).
    
    Args:
        filters: A dictionary containing any of the filter arguments below.
        query: Search term to match against product title, tags, or vendor.
        size: Size to filter by (e.g. '8', '14'). Only returns products where this size is available and has stock > 0.
        max_price: Maximum price filter.
        is_sale: Filter by whether product is on sale (True/False).
        is_clearance: Filter by whether product is clearance (True/False).
        vendor: Filter by vendor name.
        tags: Comma-separated list of tags to filter by. Product must match at least one of these tags.
    """
    if filters and isinstance(filters, dict):
        query = filters.get('query', query)
        size = filters.get('size', size)
        max_price = filters.get('max_price', max_price)
        is_sale = filters.get('is_sale', is_sale)
        is_clearance = filters.get('is_clearance', is_clearance)
        vendor = filters.get('vendor', vendor)
        tags = filters.get('tags', tags)

    products = db.get_products()
    results = []
    
    # Convert tags filter to a list of clean tags if provided
    filter_tags = [t.strip().lower() for t in tags.split(',')] if tags else []

    for p in products:
        # 1. Filter by query (tokenized match to support search terms like 'modest evening gown')
        if query:
            # We strip stop words, prepositions, numbers, and pronouns.
            # Numbers are ignored because price and size limits are handled by specific filters.
            stop_words = {
                'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', 'your', 'yours', 
                'he', 'him', 'his', 'she', 'her', 'it', 'its', 'they', 'them', 'their', 'what', 'which', 
                'who', 'whom', 'this', 'that', 'these', 'those', 'am', 'is', 'are', 'was', 'were', 'be', 
                'been', 'being', 'have', 'has', 'had', 'having', 'do', 'does', 'did', 'doing', 'a', 'an', 
                'the', 'and', 'but', 'if', 'or', 'because', 'as', 'until', 'while', 'of', 'at', 'by', 'for', 
                'with', 'about', 'against', 'between', 'into', 'through', 'during', 'before', 'after', 
                'above', 'below', 'to', 'from', 'up', 'down', 'in', 'out', 'on', 'off', 'over', 'under', 
                'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all', 
                'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 
                'only', 'own', 'same', 'so', 'than', 'too', 'very', 's', 't', 'can', 'will', 'just', 'don', 
                'should', 'now', 'gown', 'gowns', 'dress', 'dresses', 'style', 'item', 'clothing', 'need', 
                'want', 'buy', 'prefer', 'something', 'size', 'preferring', 'looking', 'bestsellers', 
                'bestseller', 'preferred', 'styles'
            }
            # Extract alphabetic words that are not in the stop_words set
            words = [
                w.strip().lower() 
                for w in query.replace(',', ' ').replace(';', ' ').split() 
                if w.strip() and w.strip().lower().isalpha() and w.strip().lower() not in stop_words
            ]
            if words:
                matched_all = True
                for word in words:
                    in_title = word in p['title'].lower()
                    in_vendor = word in p['vendor'].lower()
                    in_tags = any(word in t for t in p['tags'])
                    if not (in_title or in_vendor or in_tags):
                        matched_all = False
                        break
                if not matched_all:
                    continue
            elif len(query.split()) <= 2:
                # Fallback to direct substring search if all tokens are stripped but it's a short query (e.g. 'gown')
                q = query.lower().strip()
                if q:
                    in_title = q in p['title'].lower()
                    in_vendor = q in p['vendor'].lower()
                    in_tags = any(q in t for t in p['tags'])
                    if not (in_title or in_vendor or in_tags):
                        continue
                
        # 2. Filter by size (must be in sizes_available AND stock must be > 0)
        if size:
            size_str = str(size).strip()
            if size_str not in p['sizes_available']:
                continue
            stock = p['stock_per_size'].get(size_str, 0)
            if stock <= 0:
                continue
                
        # 3. Filter by max_price
        if max_price is not None:
            if p['price'] > float(max_price):
                continue
                
        # 4. Filter by is_sale
        if is_sale is not None:
            if p['is_sale'] != is_sale:
                continue
                
        # 5. Filter by is_clearance
        if is_clearance is not None:
            if p['is_clearance'] != is_clearance:
                continue
                
        # 6. Filter by vendor
        if vendor:
            if p['vendor'].lower() != vendor.lower().strip():
                continue
                
        # 7. Filter by tags (must contain at least one of the tags)
        if filter_tags:
            if not any(ft in p['tags'] for ft in filter_tags):
                continue
                
        results.append(p)
        
    # Sort results: Prioritize sale items (True first), then by bestseller_score (highest first)
    # Python sorting is stable. Let's sort by bestseller_score descending first, then by is_sale descending.
    results.sort(key=lambda x: x['bestseller_score'], reverse=True)
    results.sort(key=lambda x: x['is_sale'], reverse=True)
    
    # Format return string for LLM readability
    if not results:
        return "No products found matching the given filters."
        
    return json.dumps(results, indent=2)


def get_product(product_id: str) -> str:
    """
    Get the details of a single product by product_id.
    
    Args:
        product_id: The ID of the product (e.g. 'P0001').
    """
    p = db.get_product_by_id(product_id)
    if not p:
        return json.dumps({"error": f"Product with ID '{product_id}' does not exist. Please check the ID and try again."})
    return json.dumps(p, indent=2)


def get_order(order_id: str) -> str:
    """
    Get the details of a single order by order_id.
    
    Args:
        order_id: The ID of the order (e.g. 'O0001').
    """
    o = db.get_order_by_id(order_id)
    if not o:
        return json.dumps({"error": f"Order with ID '{order_id}' does not exist. Please check the ID and try again."})
    return json.dumps(o, indent=2)


def evaluate_return(order_id: str, current_date: str = None) -> str:
    """
    Evaluate return eligibility for an order based on policy rules.
    Checks return windows, sale/clearance conditions, vendor exceptions, and exchange eligibility.
    
    Args:
        order_id: The ID of the order to evaluate.
        current_date: Optional. The current date for evaluation (YYYY-MM-DD). If omitted, defaults to '2026-02-28'.
    """
    order = db.get_order_by_id(order_id)
    if not order:
        return json.dumps({
            "is_eligible": False, 
            "error": f"Order with ID '{order_id}' does not exist. Return cannot be evaluated."
        })
        
    product = db.get_product_by_id(order['product_id'])
    if not product:
        return json.dumps({
            "is_eligible": False, 
            "error": f"Product with ID '{order['product_id']}' for this order does not exist."
        })
        
    # Default simulation date if none provided is '2026-02-28'
    if not current_date:
        current_date_str = "2026-02-28"
    else:
        current_date_str = current_date
        
    try:
        o_date = datetime.strptime(order['order_date'], "%Y-%m-%d").date()
        c_date = datetime.strptime(current_date_str, "%Y-%m-%d").date()
    except Exception as e:
        return json.dumps({
            "is_eligible": False, 
            "error": f"Invalid date format: {str(e)}. Use YYYY-MM-DD."
        })
        
    days_elapsed = (c_date - o_date).days
    
    # Check eligibility rules
    vendor = product['vendor']
    is_clearance = product['is_clearance']
    is_sale = product['is_sale']
    
    # Determine return window
    if is_clearance:
        return_window = 0
    elif vendor.lower() == 'nocturne':
        return_window = 21
    elif is_sale:
        return_window = 7
    else:
        return_window = 14
        
    # Check if within window
    if is_clearance:
        is_eligible = False
        reason = "Clearance items are final sale. Not eligible for return or exchange."
        return_type = "none"
    elif days_elapsed < 0:
        is_eligible = False
        reason = f"Current date {current_date_str} is before order date {order['order_date']}."
        return_type = "none"
    elif days_elapsed > return_window:
        is_eligible = False
        reason = f"Return window expired. The return window is {return_window} days (order date: {order['order_date']}, current evaluation date: {current_date_str}, {days_elapsed} days elapsed)."
        return_type = "none"
    else:
        is_eligible = True
        reason = f"Within return window of {return_window} days ({days_elapsed} days elapsed)."
        
        # Determine refund policy
        if vendor.lower() == 'aurelia couture':
            return_type = "exchange_only"
            reason += " Vendor policy for Aurelia Couture: Exchanges only, no refunds."
        elif is_sale:
            return_type = "store_credit"
            reason += " Sale item policy: Store credit only."
        else:
            return_type = "refund"
            reason += " Normal item policy: Full refund."
            
    # List available sizes for exchange (any size with stock > 0)
    exchange_sizes_available = [
        size for size, stock in product['stock_per_size'].items() if stock > 0
    ]
    
    evaluation = {
        "order_id": order['order_id'],
        "customer_id": order['customer_id'],
        "order_date": order['order_date'],
        "current_date": current_date_str,
        "days_elapsed": days_elapsed,
        "product_id": product['product_id'],
        "product_title": product['title'],
        "vendor": vendor,
        "is_sale": is_sale,
        "is_clearance": is_clearance,
        "return_window_days": return_window,
        "is_eligible": is_eligible,
        "return_type": return_type,
        "reason": reason,
        "exchange_sizes_available": exchange_sizes_available
    }
    
    return json.dumps(evaluation, indent=2)

if __name__ == "__main__":
    # Test tools
    print("Testing search_products:")
    print(search_products(query="gown", max_price=300.0, size="8"))
    
    print("\nTesting get_product P0001:")
    print(get_product("P0001"))
    
    print("\nTesting get_order O0001:")
    print(get_order("O0001"))
    
    print("\nTesting evaluate_return O0001:")
    print(evaluate_return("O0001"))
