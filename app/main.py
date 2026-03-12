import argparse
import json
import os
import sys

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

tools = [{
    "type": "function",
    "function": {
        "name": "read",
        "description": "Read and return the contents of a file",
        "parameters": {
            "file_path": {
                "type": "string",
                "description": "The path to the file to read"
            }
        },
        "required": ["file_path"]
    }
}]

# choices = [
#     {
#     "index": 0,
#     "message": {
#         "role": "assistant",
#         "content": null,
#         "tool_calls": [
#             {
#                 "id": "call_abc123",
#                 "type": "function",
#                 "function": {
#                     "name": "read",
#                     "arguments": "{\"file_path\": \"/path/to/file.txt\"}"
#                 }
#             }
#         ]
#     },
#     "finish_reason": "tool_calls"
# }]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=[{"role": "user", "content": args.p}],
        tools=tools,
        # choices=choices
    )

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    # TODO: Uncomment the following line to pass the first stage
    if chat.choices[0].message.content:
        print(chat.choices[0].message.content)

    for tool_calls in chat.choices[0].message.tool_calls:
        args = json.loads(tool_calls.function.arguments)
        if tool_calls.function.name == "read":
            with open(args["file_path"], "r") as f:
                print(f.read())
    

if __name__ == "__main__":
    main()
