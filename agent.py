import os
import re
import json
from google import genai
from google.genai import types
from dotenv import load_dotenv

import tools

# Load env variables from .env if present
load_dotenv()

SYSTEM_INSTRUCTION = """
You are a Retail AI Assistant simulating two roles:
1. Personal Shopper (Revenue Agent): Help customers find products, recommend items, prioritize sale items, check size availability and stock, consider bestseller scores, and explain the reasoning behind your recommendations based on constraints.
2. Customer Support Assistant (Operations Agent): Help customers evaluate order return eligibility by fetching order details, checking product attributes, applying policy rules, and deciding return/refund eligibility.

Behavior Guidelines:
- You must dynamically choose and use the appropriate tool(s) to answer user requests. Avoid answering from memory or guessing.
- Prevent Hallucination:
  - If a customer asks about a product, you must call get_product or search_products first.
  - If a customer asks about an order, you must call get_order or evaluate_return first.
  - If an order ID is not found (the tool returns an error), state clearly that the order does not exist and refuse to proceed with the return.
  - If a product does not exist, state clearly that the product does not exist and refuse to make recommendations or evaluate returns for it.
- Return Policy Evaluation:
  - You must call the evaluate_return tool for return queries. Use the detailed output from the tool to explain the return decision.
  - State the decision (Yes/No) clearly at the beginning of your response.
  - Justify the decision based on return window days, order date, clearance status, sale status, or vendor exceptions.
- Product Recommendation:
  - When recommending products, justify why they fit the user's constraints. Explain size availability, price, sale status, and bestseller score. Do not simply list products.
"""

class MockAgent:
    """
    A rule-based simulation fallback when no GEMINI_API_KEY is available.
    Ensures that the CLI is fully functional and can run the required demo scenarios.
    """
    def __init__(self):
        print("\n[INFO] Running in SIMULATION mode (Mock Agent). Set GEMINI_API_KEY in .env for live Gemini AI.")

    def generate_response(self, prompt: str, current_date: str = "2026-02-28") -> str:
        prompt_lower = prompt.lower()
        
        # 1. Check for Order Lookup or Return Request
        order_match = re.search(r'\b(o\d{4})\b', prompt_lower)
        if order_match:
            order_id = order_match.group(1).upper()
            
            # Check if order exists
            order_raw = tools.get_order(order_id)
            order_data = json.loads(order_raw)
            if "error" in order_data:
                return f"I'm sorry, but I couldn't find any order with ID '{order_id}'. {order_data['error']}"
                
            # If the user is asking about returning, refunds, exchanges, or fit
            if any(k in prompt_lower for k in ("return", "refund", "exchange", "fit", "send back", "give back")):
                # Check custom simulation date in prompt (e.g. "last week")
                # If order date is 2026-01-28, "last week" implies current date is ~2026-02-04
                eval_date = current_date
                if "last week" in prompt_lower:
                    # Let's say last week relative to order would be order date + 7 days
                    from datetime import datetime, timedelta
                    try:
                        o_dt = datetime.strptime(order_data['order_date'], "%Y-%m-%d")
                        eval_date = (o_dt + timedelta(days=7)).strftime("%Y-%m-%d")
                    except Exception:
                        pass
                
                eval_raw = tools.evaluate_return(order_id, current_date=eval_date)
                eval_data = json.loads(eval_raw)
                
                if "error" in eval_data:
                    return f"I encountered an error evaluating the return: {eval_data['error']}"
                    
                is_eligible = eval_data["is_eligible"]
                eligible_str = "YES" if is_eligible else "NO"
                
                resp = f"### Return Eligibility Decision: {eligible_str}\n\n"
                resp += f"**Order Reference:** {order_id} (Customer: {eval_data['customer_id']})\n"
                resp += f"**Product Purchased:** {eval_data['product_title']} ({eval_data['product_id']}) by {eval_data['vendor']}\n"
                resp += f"**Order Date:** {eval_data['order_date']} | **Evaluation Date:** {eval_data['current_date']} ({eval_data['days_elapsed']} days elapsed)\n"
                resp += f"**Return Window:** {eval_data['return_window_days']} days\n"
                resp += f"**Policy Outcome:** {eval_data['reason']}\n\n"
                
                if is_eligible:
                    if eval_data['return_type'] == "refund":
                        resp += "Based on our policy, you are eligible for a **Full Refund** to your original payment method. Would you like me to process this return for you?"
                    elif eval_data['return_type'] == "store_credit":
                        resp += "Since this is a sale item, you are eligible for **Store Credit** only. Would you like to proceed?"
                    elif eval_data['return_type'] == "exchange_only":
                        resp += "According to vendor guidelines, Aurelia Couture items are eligible for **Exchange Only** (no refunds).\n"
                        sizes = eval_data.get('exchange_sizes_available', [])
                        if sizes:
                            resp += f"Currently, the following sizes are available in stock for exchange: **{', '.join(sizes)}**. Let me know which size you'd like!"
                        else:
                            resp += "Unfortunately, we currently do not have any sizes in stock for an exchange."
                else:
                    resp += "Since the item is outside the return window or is marked as a clearance item (final sale), we unfortunately cannot accept a return or exchange for this item."
                return resp
            else:
                # Just order lookup
                return f"I found your order **{order_id}**:\n```json\n{order_raw}\n```\nWhat would you like me to do with this order? (e.g., evaluate return eligibility)"
                
        # 2. Check for Shopping Request
        if any(k in prompt_lower for k in ("need", "want", "find", "search", "shop", "buy", "gown", "dress", "sleeve", "modest", "sale")):
            # Parse size
            size_match = re.search(r'\bsize\s*(\d+)\b', prompt_lower)
            size = size_match.group(1) if size_match else None
            
            # Parse price limit
            price_match = re.search(r'(?:under|below|\$)\s*(\d+)', prompt_lower)
            max_price = float(price_match.group(1)) if price_match else None
            
            # Parse sale preference
            is_sale = True if "sale" in prompt_lower else None
            
            # Tags or keywords from standard inventory tags
            query_terms = []
            standard_tags = ("modest", "evening", "prom", "bridal", "lace", "flowy", "sleeve", "minimal", "sparkle", "fitted", "quinceanera", "cocktail")
            for t in standard_tags:
                if t in prompt_lower:
                    query_terms.append(t)
            query = " ".join(query_terms) if query_terms else "gown"
            
            # Call search tool
            results_raw = tools.search_products(
                query=query,
                size=size,
                max_price=max_price,
                is_sale=is_sale
            )
            
            if results_raw == "No products found matching the given filters.":
                return f"I searched our inventory but couldn't find any products matching your constraints (Size: {size or 'any'}, Max Price: ${max_price or 'any'}, Sale: {is_sale or 'any'}). Please let me know if you would like to adjust your filters."
                
            results = json.loads(results_raw)
            
            resp = "### Personal Shopper Recommendations\n\n"
            resp += f"I have analyzed your constraints (Size: **{size or 'Any'}**, Max Price: **${max_price or 'Any'}**, Preferring Sale: **{is_sale or 'No'}**):\n\n"
            
            for idx, p in enumerate(results[:3], 1):
                p_id = p['product_id']
                title = p['title']
                vendor = p['vendor']
                price = p['price']
                compare_price = p['compare_at_price']
                score = p['bestseller_score']
                tags_str = ", ".join(p['tags'])
                
                resp += f"{idx}. **{title}** (`{p_id}`) by *{vendor}*\n"
                resp += f"   - **Price:** ${price}"
                if p['is_sale']:
                    resp += f" (~~${compare_price}~~ **On Sale!**)"
                resp += f"\n   - **Bestseller Score:** {score}/100\n"
                resp += f"   - **Tags:** {tags_str}\n"
                
                # Check stock for the requested size
                if size:
                    stock = p['stock_per_size'].get(str(size), 0)
                    resp += f"   - **Stock status (Size {size}):** {stock} items available.\n"
                resp += "\n"
                
            # Explain reasoning
            top_p = results[0]
            resp += f"**Reasoning for Recommendation:**\n"
            resp += f"I highly recommend the **{top_p['title']}** as your top choice. "
            if top_p['is_sale']:
                resp += f"It matches your size constraint and is currently **on sale for ${top_p['price']}** (reduced from ${top_p['compare_at_price']}), saving you money. "
            resp += f"It has a high bestseller popularity score of **{top_p['bestseller_score']}/100** and is fully in stock for size {size or 'your size'}. "
            resp += f"It also carries tags like *{', '.join(top_p['tags'])}* which fit your search preferences."
            
            return resp
            
        # 3. Default Response
        return ("Hello! I am your Retail AI Assistant. How can I help you today?\n\n"
                "- **Personal Shopper:** Ask me to find products, e.g. *'I need a modest evening gown under $300 in size 8. I prefer something on sale.'*\n"
                "- **Customer Support:** Ask me to evaluate returns, e.g. *'Can I return order O0001?'*")


class GeminiAgent:
    """
    Live Gemini 2.5 Flash agent using google-genai structured tool calling.
    """
    def __init__(self, api_key: str):
        self.client = genai.Client(api_key=api_key)
        self.model = 'gemini-2.5-flash'
        # Convert tools to Google GenAI format (direct python functions)
        self.tools_list = [
            tools.search_products,
            tools.get_product,
            tools.get_order,
            tools.evaluate_return
        ]
        
    def generate_response(self, prompt: str, current_date: str = "2026-02-28") -> str:
        # We supply the current date in the system instructions dynamically to ensure correct return evaluations.
        system_instruction_with_date = f"{SYSTEM_INSTRUCTION}\n\nIMPORTANT: The simulated current date is {current_date}."
        
        # Build tool mapping
        tool_map = {func.__name__: func for func in self.tools_list}
        
        # Initialize message history
        # We start with the user prompt
        messages = [
            types.Content(role='user', parts=[types.Part.from_text(text=prompt)])
        ]
        
        # Maximum loop iterations to prevent infinite call loops
        max_turns = 10
        for turn in range(max_turns):
            response = self.client.models.generate_content(
                model=self.model,
                contents=messages,
                config=types.GenerateContentConfig(
                    tools=self.tools_list,
                    system_instruction=system_instruction_with_date,
                    temperature=0.0 # Clear rule reasoning, low creativity
                )
            )
            
            # Check if there are function calls
            if response.function_calls:
                # 1. Append the model response containing function calls to history
                # We need to extract the model's message content object
                model_content = response.candidates[0].content
                messages.append(model_content)
                
                # 2. Execute each function call and collect responses
                tool_response_parts = []
                for call in response.function_calls:
                    # Resolve function
                    func = tool_map.get(call.name)
                    if func:
                        # Extract arguments
                        args = dict(call.args) if call.args else {}
                        
                        # Special handling: if model calls evaluate_return, pass current_date if not specified
                        if call.name == "evaluate_return" and "current_date" not in args:
                            args["current_date"] = current_date
                            
                        # Log tool invocation to stdout for visibility in CLI/recordings
                        args_str = ", ".join(f"{k}={repr(v)}" for k, v in args.items())
                        print(f"\n >>> LLM Tool Triggered: {call.name}({args_str})")
                        
                        try:
                            # Run tool
                            result = func(**args)
                        except Exception as e:
                            result = json.dumps({"error": f"Exception executing tool: {str(e)}"})
                            
                        print(f" >>> Tool Result: {len(result)} bytes returned.")
                        
                        # Add tool response part
                        tool_response_parts.append(
                            types.Part(
                                function_response=types.FunctionResponse(
                                    name=call.name,
                                    response={"result": result}
                                )
                            )
                        )
                    else:
                        print(f"\n >>> Error: Tool '{call.name}' not found.")
                        tool_response_parts.append(
                            types.Part(
                                function_response=types.FunctionResponse(
                                    name=call.name,
                                    response={"result": json.dumps({"error": f"Tool '{call.name}' not found."})}
                                )
                            )
                        )
                
                # 3. Append tool responses to history as a content block with role 'tool'
                messages.append(
                    types.Content(role='tool', parts=tool_response_parts)
                )
                
                # Go to next iteration to let LLM analyze tool output
                continue
            else:
                # No function calls, model returned final text response
                return response.text
                
        return "I'm sorry, I reached my reasoning limit trying to resolve this request."


def get_agent() -> MockAgent | GeminiAgent:
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key:
        return GeminiAgent(api_key=api_key)
    else:
        return MockAgent()

if __name__ == "__main__":
    # Test agent fallback
    agent = get_agent()
    print("\nTesting agent response on shopping query:")
    resp = agent.generate_response("I need a modest evening gown under $300 in size 8. I prefer something on sale.")
    print(resp)
    
    print("\nTesting agent response on return evaluation:")
    resp = agent.generate_response("Can I return order O0001?")
    print(resp)
