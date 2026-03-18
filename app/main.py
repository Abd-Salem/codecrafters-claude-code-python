import argparse
import os
import sys
import json
import subprocess

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    messages = [{"role": "user", "content": args.p}]
    
    # loop until complete
    while True:
        # send request and recieve request
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools = [
                    {
                        'type': 'function',
                        'function':  {
                            'name': 'Read',
                            'description': 'Read and return the content of the file',
                            'parameters': {
                                'type': 'object',
                                'properties': {
                                    'file_path': {
                                        'type': 'string',
                                        'description': 'The path to the file to read'
                                        }
                                    },
                                'required': ['file_path']
                            }
                        }
                    },
                        {
                        "type": "function",
                        "function": {
                            "name": "Write",
                            "description": "Write content to a file",
                            "parameters": {
                            "type": "object",
                            "required": ["file_path", "content"],
                            "properties": {
                                "file_path": {
                                "type": "string",
                                "description": "The path of the file to write to"
                                },
                                "content": {
                                "type": "string",
                                "description": "The content to write to the file"
                                }
                            }
                            }
                        }
                        },
                            {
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
                ]
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")
        
        message = chat.choices[0].message

        # assistant message dict
        ass_message = {'role':'assistant', 'content':message.content}

        # check for tool calls
        if hasattr(message, 'tool_calls') and message.tool_calls:
            # list of data
            tool_calls_data = [{
                'id' : tool_call.id,
                'type' : tool_call.type,
                'function' : {
                    'name' : tool_call.function.name,
                    'arguments' : tool_call.function.arguments
                }
            } for tool_call in message.tool_calls]
            
            ass_message['tool_calls'] = tool_calls_data
            messages.append(ass_message)


        # check for tool calls
        if hasattr(message, 'tool_calls') and message.tool_calls:
            # loop over recieved tool calls
            for tool_call in message.tool_calls:

                # get function name
                fun_name = tool_call.function.name

                # get id of tool call
                tool_call_id = tool_call.id

                # arguments as dict type 
                args_dict = json.loads(tool_call.function.arguments)

                if fun_name == 'Read':
                    # excecute Read tool
                    path = args_dict['file_path']
                    with open(path, 'r') as f:
                        content = f.read()
                    
                    # update message
                    messages.append({
                        'role' : 'tool',
                        'tool_call_id' : tool_call_id,
                        'content' : content
                        })

                elif fun_name == 'Write':
                    # get file path
                    path = args_dict['file_path']
                    content = args_dict['content']     # get content
                    os.makedirs(os.path.dirname(path), exist_ok=True)   # create dir if not exist
                    with open(path, 'w') as f:
                        f.write(content)    # write content

                        # update messages
                    messages.append({
                        'role' : 'tool',
                        'tool_call_id': tool_call.id,
                        'content' : f'Written in {path}'
                    })   
                elif fun_name == 'Bash': 
                    cmd = args_dict['command']
                    result = subprocess.run(cmd, shell=True, capture_output=True,
                                             text=True,  cwd=os.path.dirname(os.path.abspath(__file__)))
                    output = result.stdout + result.stderr
                    messages.append({
                        'role' : 'tool',
                        'tool_call_id' : tool_call.id,
                        'content' : output if output else 'Command executed successfully'
                    })
        else:
             print(message.content)
             break


if __name__ == "__main__":
    main()
