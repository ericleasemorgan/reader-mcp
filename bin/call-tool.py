#!/usr/bin/env python

# call-tool.py - a front-end to the tools of the Reader MCP server

# configure
MODEL         = 'glm-5.2:cloud'
SYSTEMPROMPT  = './etc/system-prompt.txt'
SERVER_SCRIPT = '/Users/eric/Documents/reader-mcp/bin/server.py'  # The script that starts your MCP server

# require
from asyncio                    import run
from mcp                        import ClientSession
from mcp.client.stdio           import stdio_client, StdioServerParameters
from ollama                     import chat
from sys                        import argv, exit
from json                       import loads

# do the work
async def main( carrel, tool, extra_args, systemPrompt ) :

    # Build the arguments dictionary dynamically
    tool_args = { 'carrel': carrel }
    tool_args.update(extra_args)

    # Configure the server parameters for stdio
    # This tells the client to run "python server.py" as a subprocess
    server_params = StdioServerParameters(
        command="python",
        args=[SERVER_SCRIPT],
        env=None # Pass environment variables here if your server needs them
    )

    try:
        # Spawn the server process and connect via stdio
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                # Call the tool and check for server-side errors
                result = await session.call_tool( tool, tool_args )
                
                if result.isError:
                    print(f"Server returned an error for tool '{tool}': {result.content[0].text}")
                    return
                
                tool_output = result.content[0].text
                
    except Exception as e:
        print(f"Error connecting to MCP server or calling tool: {str(e)}")
        return

    try:
        # Pass the tool result to the LLM
        response = chat(
            model=MODEL,
            messages=[
                { "role": "system", "content": systemPrompt, },
                { "role": "user", "content": tool_output, },
            ],
        )
        print(response["message"]["content"])
        
    except Exception as e:
        print(f"Error communicating with Ollama/LLM: {str(e)}")


# get input
if len( argv ) != 5 : 
    exit( 'Usage: ' + argv[ 0 ] + " <carrel> <tool> <prompt> <json_args>" )

carrel = argv[ 1 ]
tool   = argv[ 2 ]
prompt = argv[ 3 ]

try:
    # Parse extra arguments like '{"query": "history"}' or '{"item": "doc123"}'
    extra_args = loads( argv[ 4 ] )
except Exception:
    exit( "Error: The 4th argument must be a valid JSON string, e.g., '{\"query\": \"cats\"}' or '{}'" )

# build the system prompt
with open( SYSTEMPROMPT ) as handle : systemPrompt = handle.read()
systemPrompt = systemPrompt.replace( '##PROMPT##', prompt )

# on my mark, get set, go
run( main( carrel, tool, extra_args, systemPrompt ) )
