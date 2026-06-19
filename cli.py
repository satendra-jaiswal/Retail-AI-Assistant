import os
import sys
import agent
import db
import tools

def print_help():
    print("""
Available Commands:
  /help                  Show this help message.
  /exit or /quit         Exit the CLI.
  /date <YYYY-MM-DD>     Change the simulated current date (default: 2026-02-28).
  /agent <live|mock>     Switch between live Gemini LLM and local Mock Agent.
  /policy                Print the store return policy text.
  /status                Print the current configuration (agent, date, api key).
""")

def main():
    print("=" * 60)
    print("         RETAIL AI ASSISTANT - SIMULATION CLI")
    print("=" * 60)
    
    # Initialize Configuration
    sim_date = "2026-02-28"
    active_agent = agent.get_agent()
    
    api_key_status = "FOUND" if os.environ.get("GEMINI_API_KEY") else "MISSING (Using Mock Fallback)"
    agent_type = "Gemini LLM Agent" if isinstance(active_agent, agent.GeminiAgent) else "Mock Agent (Simulation)"
    
    print(f"Simulated Current Date : {sim_date}")
    print(f"Active AI Agent        : {agent_type}")
    print(f"Gemini API Key         : {api_key_status}")
    print("-" * 60)
    print("Type your questions below. E.g.:")
    print(" - 'I need a modest evening gown under $300 in size 8. I prefer something on sale.'")
    print(" - 'Can I return my order O0092?'")
    print(" - 'Type /help for system commands.'")
    print("=" * 60)
    
    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting. Thank you!")
            break
            
        if not user_input:
            continue
            
        # Command Handling
        if user_input.startswith("/"):
            parts = user_input.split(maxsplit=1)
            cmd = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""
            
            if cmd in ("/exit", "/quit"):
                print("Exiting. Thank you!")
                break
            elif cmd == "/help":
                print_help()
            elif cmd == "/policy":
                print("\n--- STORE RETURN POLICY ---")
                print(db.load_policy())
                print("---------------------------")
            elif cmd == "/status":
                api_key_status = "FOUND" if os.environ.get("GEMINI_API_KEY") else "MISSING"
                agent_type = "Gemini LLM Agent" if isinstance(active_agent, agent.GeminiAgent) else "Mock Agent (Simulation)"
                print(f"\nConfiguration Status:")
                print(f"  Simulated Date: {sim_date}")
                print(f"  Active Agent  : {agent_type}")
                print(f"  API Key       : {api_key_status}")
            elif cmd == "/date":
                if not arg:
                    print("Error: Please specify a date in YYYY-MM-DD format.")
                else:
                    # Basic format validation
                    import re
                    if not re.match(r'^\d{4}-\d{2}-\d{2}$', arg):
                        print("Error: Invalid format. Please use YYYY-MM-DD.")
                    else:
                        sim_date = arg
                        print(f"Simulated current date updated to: {sim_date}")
            elif cmd == "/agent":
                if arg.lower() == "live":
                    key = os.environ.get("GEMINI_API_KEY")
                    if not key:
                        print("Error: Cannot switch to live agent. GEMINI_API_KEY is not set.")
                    else:
                        active_agent = agent.GeminiAgent(api_key=key)
                        print("Switched to Live Gemini LLM Agent.")
                elif arg.lower() == "mock":
                    active_agent = agent.MockAgent()
                    print("Switched to Mock Simulation Agent.")
                else:
                    print("Usage: /agent <live|mock>")
            else:
                print(f"Unknown command '{cmd}'. Type /help for assistance.")
            continue
            
        # Agent execution
        print("\nAssistant is thinking...")
        try:
            response = active_agent.generate_response(user_input, current_date=sim_date)
            print("\nAssistant:")
            print(response)
        except Exception as e:
            print(f"\n[ERROR] Failed to generate response: {str(e)}")

if __name__ == "__main__":
    main()
