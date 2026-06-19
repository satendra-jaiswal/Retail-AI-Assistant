# Retail AI Assistant (Simulation-Based)

This project is an agentic AI system that simulates two retail roles:
1. **Personal Shopper** (Revenue Agent): Recommends products based on tags, price caps, size stock availability, and bestseller score.
2. **Customer Support Assistant** (Operations Agent): Evaluates order returns, refunds, and exchanges based on strict policy rules.

The system uses **Structured Tool Calling** with the Google GenAI SDK (`google-genai`) to access product inventories and order histories.

---

## Features

- **Dynamic Tool Calling**: Uses Gemini's function calling to execute `search_products`, `get_product`, `get_order`, and `evaluate_return`.
- **Hallucination Prevention**: Strictly enforces programmatic lookups; refuses to answer on invalid order IDs or non-existent products.
- **Rule-Based Return Logic**: Programmatic calculation of return windows, clearance policies, vendor exceptions (Aurelia Couture, Nocturne), and stock-based size exchange suggestions.
- **Simulation Fallback (Mock Agent)**: If no Gemini API key is supplied, a built-in simulation agent takes over, enabling testing of all demo scenarios offline.
- **Interactive CLI & Automated Demo Suite**: Complete terminal interfaces to run scenario inputs.

---

## Installation & Setup

### 1. Prerequisites
- Python 3.10 or higher installed.

### 2. Clone and Install Dependencies
Navigate into the assignment folder and install the required libraries:
```bash
pip install -r requirements.txt
```

### 3. Set Up API Key (Optional for live LLM)
Create a `.env` file in the root of this project folder and add your Gemini API Key:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```
*Note: If no API key is provided, the application will launch in **SIMULATION mode (Mock Agent)** so you can still run all scenarios and test the logic.*

---

## How to Run

### Run the Interactive CLI
The interactive CLI lets you chat directly with the assistant, alter the evaluation date, and switch between agents.
```bash
python cli.py
```
**Interactive Commands inside CLI:**
- `/help` - Lists system commands.
- `/date YYYY-MM-DD` - Updates the simulated evaluation date (default: `2026-02-28`).
- `/agent <live|mock>` - Switches between the live Gemini LLM and Mock Simulation.
- `/policy` - Prints the raw store return policy.
- `/status` - Inspects current agent configuration.
- `/quit` or `/exit` - Exits the CLI.

---

## Run the Automated Demo
The demo script runs the five required evaluation scenarios in sequence:
- **Scenario 1**: Shop for a modest evening gown under $300 in size 8, sale preferred.
- **Scenario 2**: Shop for a prom dress in size 4 under $200, bestsellers preferred.
- **Scenario 3**: Return evaluation for order `O0092` (Valid return, within 14-day window).
- **Scenario 4**: Return evaluation for order `O0003` (Invalid return, clearance item).
- **Scenario 5**: Edge Case - Return evaluation for order `O9999` (Invalid order ID lookup, refuse/prevent hallucination).

To execute the demo suite:
```bash
python run_demo.py
```

---

## Codebase Map
- [db.py](db.py): CSV database parser and cache interface.
- [tools.py](tools.py): Programmatic implementations of search, retrieval, and policy return math.
- [agent.py](agent.py): Router for live Gemini LLM tool execution loop and Mock Agent fallback.
- [cli.py](cli.py): Interactive console loop.
- [run_demo.py](run_demo.py): Automated demo test suite.
- [architecture_document.md](architecture_document.md): System architecture and design documentation.
