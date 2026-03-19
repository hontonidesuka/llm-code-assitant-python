import argparse
import json
import os
import sys
import subprocess
from typing import *

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

def call_tool(function_name: str, **kwargs: Any):
    if function_name == "Read":
        with open(kwargs["file_path"]) as f:
            return (f.read())
    elif function_name == "Write":
        with open(kwargs["file_path"], "w") as f:
            f.write(kwargs["content"])
        return "OK"
    elif function_name == "Bash":
        result = subprocess.run(kwargs["command"], shell=True, capture_output=True, text=True)
        if result.stderr:
            return f"Error: {result.stderr}"
        else:
            return result.stdout
    else:
        raise ValueError(f"Invalid tool: {function_name}")
        
def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    read_tool = {
        "type": "function",
        "function": {
            "name": "Read",
            "description": "Read and return the contents of a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path to the file to read"
                    }
                },
                "required": ["file_path"]
            }
        }
    }

    write_tool = {
        "type": "function",
        "function": {
            "name": "Write",
            "description": "Write content to a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path to the file to write to"
                    },
                    "content": {
                        "type": "string",
                        "description": "The content to write to the file"
                    }
                },
                "required": ["file_path", "content"]
            }
        }
    }

    bash_tool = {
        "type": "function",
        "function": {
            "name": "Bash",
            "description": "Execute a shell command",
            "parameters": {
            "type": "object",
            "required": ["command"],
            "properties": {
                "command": {
                "type": "string",
                "description": "The command to execute"
                }
            }
            }
        }
    }

    tools = [
        read_tool,
        write_tool,
        bash_tool
    ]

    messages=[{"role": "user", "content": args.p}]
    
    while True:

        chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=messages,
        tools=tools,
    )
        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        response = chat.choices[0].message
        response_dict = {
            "role": response.role,
            "content": response.content,
            "tool_calls": [{
                "id": tool_call.id,
                "type": tool_call.type,
                "function": {
                    "name": tool_call.function.name,
                    "arguments": tool_call.function.arguments
                }
            } for tool_call in response.tool_calls] if response.tool_calls else []

        }

        messages.append(response_dict)
        

        # You can use print statements as follows for debugging, they'll be visible when running tests.
        print("Logs from your program will appear here!", file=sys.stderr)

        # TODO: Uncomment the following line to pass the first stage
        if response.tool_calls:
            for tool_call in response.tool_calls:
                function_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)
                result = call_tool(function_name, **arguments)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })
        else:
            print(response.content)
            break
        

if __name__ == "__main__":
    main()
