import uuid
from sales_main import invoke
from typing import Dict, Any

if __name__ == "__main__":
    USER_ID = "Sales_Test_Main"
    THREAD_ID = str(uuid.uuid4())

    print("=== SALES AGENT TEST ===")
    print(f"Thread ID: {THREAD_ID}")
    print("Type 'exit' to quit.\n")

    while True:
        user_text = input("You: ").strip()

        if not user_text:
            continue  # Skip if the user input is empty

        if user_text.lower() in ("exit", "quit"):
            break

        # Minimal message payload
        payload = {"prompt": user_text, "user": USER_ID, "thread_id": THREAD_ID}

        try:
            # Run the agent workflow using the invoke function
            print(f"Sending payload to invoke: {payload}")
            result = invoke(payload)  # Here we store the result in 'result'
            print(f"Received result: {result}")  # Print the result directly
        except Exception as e:
            print("Error during workflow invocation:", e)
            continue

        # Extract the messages from the result
        msgs = result.get("generated_sql") or []
        if not msgs:
            print("Assistant: (no response)")
            continue
        

        print("Assistant:", msgs)
