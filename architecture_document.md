# Architecture Document: Retail AI Assistant (Simulation-Based)

This document provides a detailed overview of the system architecture, design decisions, tool-calling mechanisms, and hallucination prevention strategies implemented for the Retail AI Assistant.

---

## 1. System Architecture Overview

The system is designed following the **Separation of Concerns (SoC)** and **Model-View-Controller (MVC)** architectural patterns to ensure high maintainability, testability, and clarity. By isolating raw data parsing, programmatic calculation, and LLM reasoning, we decouple the AI's cognitive capabilities from deterministic business rules.

```
       +--------------------------------------------+
       |             CLI / run_demo.py              |
       |  (Interactive & Automated Interfaces)      |
       +---------------------+----------------------+
                             | Users Prompt
                             v
       +--------------------------------------------+
       |                  agent.py                  |
       |  (Gemini LLM Agent / Mock Agent Router)    |
       +----------+----------------------+----------+
                  |                      |
      Decides to  |                      | Calls functions
      call tools  |                      | programmatically
                  v                      v
       +--------------------------------------------+
       |                  tools.py                  |
       |  (Structured Tools for Data Access)        |
       +---------------------+----------------------+
                             | Reads parsed data
                             v
       +--------------------------------------------+
       |                   db.py                    |
       |  (CSV Parsing & In-Memory Data Store)      |
       +--------------------------------------------+
```

### Components Description
1. **Database & Parsers (`db.py`)**: Responsible for reading the source CSV (`product_inventory.csv`, `orders.csv`) and text (`policy.txt`) files. It sanitizes field types (converting price to float, tags to lowercase lists, and safely parsing Pythonic nested single-quote dictionaries in `stock_per_size` using `ast.literal_eval`). It exposes clean query APIs to the rest of the application.
2. **Structured Tools (`tools.py`)**: Implements the exact tools required by the system signature:
   - `search_products(filters)`: Supports keyword searches, tag filtering, size checking, stock checks, and price limits. It automatically sorts the results, prioritizing sale items and ranking them by `bestseller_score` descending.
   - `get_product(product_id)`: Fetches details of a single product.
   - `get_order(order_id)`: Fetches details of a single order.
   - `evaluate_return(order_id, current_date)`: Programmatically computes return deadlines, checks item clearance/sale status, applies vendor return windows and exchange rules, and outputs a structured evaluation report.
3. **Agent Core (`agent.py`)**: Houses the LLM agent using the Google GenAI SDK (`google-genai`). It configures the model's system persona, registers the tools, and executes the tool-calling conversation loop. It also includes a robust `MockAgent` simulation mode that runs if the `GEMINI_API_KEY` is not provided, allowing offline functionality and verification of all scenario outputs.
4. **CLI & Demo Interfaces (`cli.py`, `run_demo.py`)**: Provides interactive console access and runs the automated test suite demonstrating all 5 required use-cases.

---

## 2. Dynamic Tool Selection

The live agent utilizes Gemini’s native **Function Calling** capabilities to dynamically select and invoke the required tools:
- The system instructions dictate that the agent must never guess data or answer from memory.
- For shopping requests, the model detects constraints (e.g., size, price, tag preferences) and routes them into named arguments for `search_products`.
- For support/return requests, the model detects the order reference and calls `get_order` or `evaluate_return`.
- When a tool is triggered, its python code executes locally and returns a structured JSON payload to the model. The model then synthesizes this raw data into a friendly, natural language response.

---

## 3. Minimizing Hallucination

A major requirement for this agentic system is the prevention of hallucinations (such as recommending non-existent items or blindly authorizing returns). We address this through several architectural and programmatic layers:

### A. Programmatic Refusal on Data Absence
The structured tools are designed to return strict error messages if lookup targets do not exist.
- If `get_order("O9999")` or `evaluate_return("O9999")` is called, the tool returns `{"error": "Order with ID 'O9999' does not exist..."}`.
- If `get_product("P9999")` is called, the tool returns a similar error payload.
- The agent's system instructions explicitly direct it to read these error properties and **refuse** to proceed when they are present. Because the tool results are fed directly into the model's context, the LLM cannot fabricate details about an invalid ID.

### B. Offloading Date Math to Deterministic Code
Large Language Models frequently make mathematical mistakes when calculating date differences (e.g., subtracting dates to verify return windows). 
- We completely eliminate LLM date math by calculating dates programmatically inside `tools.evaluate_return`.
- The tool uses Python’s native `datetime` module to parse the order date and the evaluation date, calculate days elapsed, compare it against the product's policy window (7 days for sale, 14 for normal, 21 for Nocturne, 0 for clearance), and explicitly output whether it is eligible.
- The LLM only acts as an *expository layer*—interpreting the tool's deterministic output (`is_eligible: False`, `reason: "Return window expired..."`) and translating it into a customer-friendly message.

### C. Size Stock Verification
Before recommending a product, the `search_products` tool verifies size stock levels. If the customer requests a size 8, the tool checks:
1. Is `"8"` in `sizes_available`?
2. Is the stock value in `stock_per_size['8'] > 0`?
If stock is 0, the item is skipped, preventing the agent from recommending out-of-stock items.

---

## 4. Return Policy Decision Tree

The return logic implemented inside `evaluate_return` executes the following policy hierarchy:

```
                          [Order & Product Lookup]
                                     |
                                     v
                        Is item marked Clearance?
                                 /       \
                          Yes   /         \ No
                               /           \
                 [REJECT: Final Sale]   Days Elapsed > Return Window?
                                          /       \
                                   Yes   /         \ No
                                        /           \
                             [REJECT: Expired]    Apply Vendor & Sale Rules:
                                                   - Aurelia Couture: Exchange Only
                                                   - Sale Item: Store Credit Only
                                                   - Normal Item: Full Refund
```

### Return Window Configurations:
- **Clearance Items**: 0 days return window (Not returnable).
- **Nocturne items**: 21 days return window.
- **Sale Items**: 7 days return window.
- **Normal Items**: 14 days return window.
