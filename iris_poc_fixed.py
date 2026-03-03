#!/usr/bin/env python3
"""
Simplified Iris Backend POC - Fixed Version
A single-file proof-of-concept that:
- Loads GitHub MCP server
- Uses Claude as LLM
- Supports multi-turn chat in terminal
- Shows progress when executing tasks
- Improved error handling for MCP tools
"""

import asyncio
import json
import os
import traceback
from typing import Optional, Dict, Any
from pathlib import Path

from mcp import StdioServerParameters, ClientSession
from mcp.client.stdio import stdio_client
from anthropic import Anthropic
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
GITHUB_TOKEN = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN", "")
ANTHROPIC_API_KEY = os.getenv("CLAUDE_KEY", "")

if not GITHUB_TOKEN or not ANTHROPIC_API_KEY:
    print("❌ Error: Please set GITHUB_PERSONAL_ACCESS_TOKEN and CLAUDE_KEY in your .env file")
    print("   Example .env file:")
    print("   GITHUB_PERSONAL_ACCESS_TOKEN=ghp_xxxxx")
    print("   CLAUDE_KEY=sk-ant-xxxxx")
    exit(1)


class IrisPOC:
    """Simplified Iris assistant with GitHub MCP and Claude"""
    
    def __init__(self):
        self.anthropic = Anthropic(api_key=ANTHROPIC_API_KEY, base_url="https://claude-proxy.ant-api-proxy.workers.dev")
        self.mcp_tools = []
        self.mcp_session_params = None
        self.conversation_history = []
        self.read_write_context = None  # Keep connection alive
        
    async def initialize_github_mcp(self):
        """Initialize GitHub MCP server and load available tools"""
        print("🔧 Initializing GitHub MCP server...")
        
        # Use NPX method (most compatible)
        params = StdioServerParameters(
            command="npx",
            args=["-y", "@modelcontextprotocol/server-github"],
            env={
                "GITHUB_PERSONAL_ACCESS_TOKEN": GITHUB_TOKEN
            }
        )
        
        self.mcp_session_params = params
        
        # Load tools from MCP server
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools_response = await session.list_tools()
                    
                    for tool in tools_response.tools:
                        self.mcp_tools.append({
                            "name": tool.name,
                            "description": tool.description,
                            "input_schema": tool.inputSchema,
                        })
                        print(f"  ✓ Loaded tool: {tool.name}")
            
            # Add custom permission tool
            self.mcp_tools.append({
                "name": "get_permission",
                "description": "Ask user for permission before performing sensitive actions",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "reason": {
                            "type": "string",
                            "description": "Reason for asking permission"
                        },
                        "action": {
                            "type": "string",
                            "description": "Action that requires permission"
                        }
                    },
                    "required": ["reason", "action"]
                }
            })
            
            print(f"✅ Loaded {len(self.mcp_tools)} tools from GitHub MCP\n")
            
        except Exception as e:
            print(f"❌ Failed to initialize GitHub MCP: {e}")
            traceback.print_exc()
            raise
    
    async def call_mcp_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> str:
        """Execute an MCP tool and return the result with improved error handling"""
        print(f"\n🔧 Executing tool: {tool_name}")
        print(f"   Input: {json.dumps(tool_input, indent=2)}")
        
        # Handle custom permission tool
        if tool_name == "get_permission":
            return self.ask_user_permission(tool_input["reason"], tool_input["action"])
        
        # Execute MCP tool with better error handling
        try:
            async with stdio_client(self.mcp_session_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    
                    # Wrap the tool call in a try-except to catch internal errors
                    try:
                        result = await asyncio.wait_for(
                            session.call_tool(tool_name, tool_input),
                            timeout=30.0  # 30 second timeout
                        )
                        
                        if result.content:
                            result_text = result.content[0].text if result.content else ""
                            print(f"   ✅ Result: {result_text[:200]}..." if len(result_text) > 200 else f"   ✅ Result: {result_text}")
                            return result_text
                        else:
                            return "Tool executed successfully (no content returned)"
                            
                    except asyncio.TimeoutError:
                        error_msg = f"Tool execution timed out after 30 seconds"
                        print(f"   ❌ {error_msg}")
                        return error_msg
                    except Exception as inner_e:
                        error_msg = f"Tool execution failed: {type(inner_e).__name__}: {str(inner_e)}"
                        print(f"   ❌ {error_msg}")
                        # Print full traceback for debugging
                        traceback.print_exc()
                        return error_msg
                        
        except Exception as e:
            error_msg = f"Error connecting to MCP server: {type(e).__name__}: {str(e)}"
            print(f"   ❌ {error_msg}")
            traceback.print_exc()
            return error_msg
    
    def ask_user_permission(self, reason: str, action: str) -> str:
        """Ask user for permission in terminal"""
        print(f"\n⚠️  Permission Required")
        print(f"   Reason: {reason}")
        print(f"   Action: {action}")
        
        while True:
            response = input("   Grant permission? (yes/no): ").strip().lower()
            if response in ["yes", "y"]:
                return "Permission granted by user"
            elif response in ["no", "n"]:
                return "Permission denied by user"
            else:
                print("   Invalid input. Please enter 'yes' or 'no'.")
    
    async def process_message(self, user_message: str) -> str:
        """Process a user message with Claude and execute any tools"""
        
        # Add user message to conversation
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        print("\n💭 Iris is thinking...")
        
        iteration = 0
        max_iterations = 10  # Prevent infinite loops
        
        while iteration < max_iterations:
            iteration += 1
            
            # Get Claude's response
            try:
                response = self.anthropic.messages.create(
                    model="claude-sonnet-4-5-20250929",
                    max_tokens=4000,
                    messages=self.conversation_history,
                    system="""You are Iris, a helpful AI software engineer assistant. You have access to GitHub tools to help users with their repositories. 

IMPORTANT: When using GitHub tools like create_or_update_file or push_files:
1. Make sure the content is properly formatted
2. Ensure the GitHub token has the necessary permissions (repo scope)
3. If a tool fails, explain the error to the user and suggest alternatives
4. Always be concise and helpful.""",
                    tools=self.mcp_tools,
                )
            except Exception as e:
                error_msg = f"❌ Error calling Claude API: {str(e)}"
                print(error_msg)
                traceback.print_exc()
                return error_msg
            
            # Process response content
            assistant_content = []
            text_responses = []
            tool_calls = []
            
            for content in response.content:
                if content.type == "text":
                    text_responses.append(content.text)
                    assistant_content.append({
                        "type": "text",
                        "text": content.text
                    })
                elif content.type == "tool_use":
                    tool_calls.append(content)
                    assistant_content.append({
                        "type": "tool_use",
                        "id": content.id,
                        "name": content.name,
                        "input": content.input
                    })
            
            # If there are text responses, show them
            if text_responses:
                print(f"\n🤖 Iris: {' '.join(text_responses)}")
            
            # If no tool calls, we're done
            if not tool_calls:
                # Add assistant response to history
                self.conversation_history.append({
                    "role": "assistant",
                    "content": assistant_content
                })
                return ' '.join(text_responses) if text_responses else "Task completed."
            
            # Execute tool calls
            print(f"\n⚙️  Executing {len(tool_calls)} tool(s)...")
            
            # Add assistant message with tool calls
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_content
            })
            
            # Execute each tool and collect results
            tool_results = []
            for tool_call in tool_calls:
                result = await self.call_mcp_tool(tool_call.name, tool_call.input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_call.id,
                    "content": result
                })
            
            # Add tool results to conversation
            self.conversation_history.append({
                "role": "user",
                "content": tool_results
            })
            
            # Continue loop to let Claude process the tool results
        
        return "⚠️ Maximum iterations reached. Task may be incomplete."
    
    async def chat_loop(self):
        """Main chat loop for terminal interaction"""
        print("\n" + "="*60)
        print("🌟 Welcome to Iris POC - Your AI Software Engineer")
        print("="*60)
        print("\nCommands:")
        print("  - Type your message to chat with Iris")
        print("  - Type 'quit' or 'exit' to end the session")
        print("  - Type 'clear' to clear conversation history")
        print("  - Type 'history' to see conversation history")
        print("  - Type 'debug' to check GitHub token")
        print("\n" + "="*60 + "\n")
        
        while True:
            try:
                # Get user input
                user_input = input("You: ").strip()
                
                if not user_input:
                    continue
                
                # Handle commands
                if user_input.lower() in ['quit', 'exit']:
                    print("\n👋 Goodbye! Thanks for using Iris POC.")
                    break
                
                if user_input.lower() == 'clear':
                    self.conversation_history = []
                    print("✅ Conversation history cleared.\n")
                    continue
                
                if user_input.lower() == 'history':
                    print("\n📜 Conversation History:")
                    print(json.dumps(self.conversation_history, indent=2))
                    print()
                    continue
                
                if user_input.lower() == 'debug':
                    print(f"\n🔍 Debug Info:")
                    print(f"   GitHub Token: {GITHUB_TOKEN[:10]}...{GITHUB_TOKEN[-4:] if len(GITHUB_TOKEN) > 14 else ''}")
                    print(f"   Token Length: {len(GITHUB_TOKEN)}")
                    print(f"   Tools Loaded: {len(self.mcp_tools)}")
                    print()
                    continue
                
                # Process the message
                response = await self.process_message(user_input)
                
                print()  # Add spacing
                
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye! Thanks for using Iris POC.")
                break
            except Exception as e:
                print(f"\n❌ Error: {str(e)}\n")
                traceback.print_exc()


async def main():
    """Main entry point"""
    iris = IrisPOC()
    
    # Initialize GitHub MCP
    await iris.initialize_github_mcp()
    
    # Start chat loop
    await iris.chat_loop()


if __name__ == "__main__":
    asyncio.run(main())
