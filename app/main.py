import argparse
import os
import sys
import json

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
                    }
                ]
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")
        
        message = chat.choices[0].message

        # assistant messages dict
        ass_message = {'role':'assistant', 'content':message.content}


        # check for tool calls
        if hasattr(message, 'tool_calls') and message.tool_calls:
            # all tool calls data
            tool_calls_data = []
            tool_calls_result = []

            # loop over recieved tool calls
            for tool_call in message.tool_calls:

                fun_name = tool_call.function.name  # get function name
                tool_call_id = tool_call.id # get id of tool call
                args_dict = json.loads(tool_call.function.arguments) # arguments as dict type 

                if fun_name == 'Read':
                    # excecute Read tool
                    path = args_dict['file_path']
                    with open(path, 'r') as f:
                        content = f.read()

                # update message
                tool_calls_result.append({
                    'role' : 'tool',
                    'tool_call_id' : tool_call_id,
                    'content' : content
                })

                # add tool call data
                tool_calls_data.append({
                    'id' : tool_call.id,
                    'type' : tool_call.type,
                    'function' : {
                        'name' : tool_call.function.name,
                        'arguments' : tool_call.function.arguments
                    }
                })
            ass_message['tool_calls'] = tool_calls_data
            messages.append(ass_message)
            messages.append(tool_calls_result)
                
        else:
             print(message.content)
             break


if __name__ == "__main__":
    main()
