import os
import agent
import db
import json

def print_separator(title):
    print("\n" + "=" * 80)
    print(f" {title}")
    print("=" * 80)

def main():
    # Setup configuration
    sim_date = "2026-02-28"
    active_agent = agent.get_agent()
    
    print_separator("RETAIL AI ASSISTANT - AUTOMATED DEMO")
    print(f"Simulated Evaluation Date: {sim_date}")
    print(f"Active Agent Instance    : {active_agent.__class__.__name__}")
    print(f"GEMINI_API_KEY Available : {'Yes' if os.environ.get('GEMINI_API_KEY') else 'No (Running in Simulation fallback)'}")
    
    # Pre-load data to print statistics
    print(f"Total Products loaded    : {len(db.get_products())}")
    print(f"Total Orders loaded      : {len(db.get_orders())}")
    
    # -------------------------------------------------------------------------
    # PART 1: Shopping Scenarios
    # -------------------------------------------------------------------------
    
    # Shopping Scenario 1
    print_separator("SCENARIO 1: Shopping (Multi-constraint: modest, evening gown, under $300, size 8, sale preferred)")
    q1 = "I need a modest evening gown under $300 in size 8. I prefer something on sale."
    print(f"Customer: \"{q1}\"")
    print("-" * 50)
    resp1 = active_agent.generate_response(q1, current_date=sim_date)
    print("\nAssistant Response:")
    print(resp1)
    
    # Shopping Scenario 2
    print_separator("SCENARIO 2: Shopping (Multi-constraint: prom dress, under $200, size 4, bestsellers preferred)")
    q2 = "I'm looking for a prom dress in size 4 under $200. Bestsellers preferred!"
    print(f"Customer: \"{q2}\"")
    print("-" * 50)
    resp2 = active_agent.generate_response(q2, current_date=sim_date)
    print("\nAssistant Response:")
    print(resp2)
    
    # -------------------------------------------------------------------------
    # PART 2: Support Scenarios
    # -------------------------------------------------------------------------
    
    # Support Scenario 1 (Valid return/refund window)
    print_separator("SCENARIO 3: Support (Valid Return: Order O0092 - Normal item, 4 days elapsed, within 14-day window)")
    q3 = "Order O0092 - I bought this dress last week. It doesn't fit. Can I return it?"
    print(f"Customer: \"{q3}\"")
    print("-" * 50)
    # The order date of O0092 is 2026-02-24. Evaluation date 2026-02-28.
    resp3 = active_agent.generate_response(q3, current_date=sim_date)
    print("\nAssistant Response:")
    print(resp3)
    
    # Support Scenario 2 (Invalid return - Clearance/Final sale item)
    print_separator("SCENARIO 4: Support (Invalid Return: Order O0003 - Clearance item, final sale policy)")
    q4 = "Order O0003 - Can I return this item?"
    print(f"Customer: \"{q4}\"")
    print("-" * 50)
    # Product is P0018 which is clearance = True.
    resp4 = active_agent.generate_response(q4, current_date=sim_date)
    print("\nAssistant Response:")
    print(resp4)
    
    # -------------------------------------------------------------------------
    # PART 3: Edge Cases
    # -------------------------------------------------------------------------
    
    # Edge Case (Invalid Order ID Lookup)
    print_separator("SCENARIO 5: Edge Case (Invalid Order ID lookup - Refusal to prevent hallucination)")
    q5 = "Order O9999 - I want to return this dress."
    print(f"Customer: \"{q5}\"")
    print("-" * 50)
    resp5 = active_agent.generate_response(q5, current_date=sim_date)
    print("\nAssistant Response:")
    print(resp5)
    
    print("\n" + "=" * 80)
    print(" DEMO COMPLETED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    main()
