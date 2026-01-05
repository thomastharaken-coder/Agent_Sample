\# Sales Agent Test



\## Overview



This project allows you to interact with a sales agent that processes user inputs. It uses the `invoke` function to send user inputs as a payload, receive responses, and display them on the terminal.



\## How to Use



\### Calling the `invoke` function



To use the `invoke` function, you need to pass a dictionary payload containing:



\- `prompt`: The user's input query.

\- `user`: A unique identifier for the user.

\- `thread\_id`: A unique thread ID.



\### Example



```python

import uuid

from main import invoke

from typing import Dict, Any



\# Prepare the payload with user query and identifiers

USER\_ID = "Sales\_Test\_Main"

THREAD\_ID = str(uuid.uuid4())

payload = {"prompt": "What are the latest sales figures for product X?", "user": USER\_ID, "thread\_id": THREAD\_ID}



\# Call the invoke function with the prepared payload

result = invoke(payload)



\# Output the result

print(f"Received result: {result}")



