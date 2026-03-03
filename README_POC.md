# Iris POC - Simplified Backend

A simplified proof-of-concept version of the Iris backend in a single Python file.

## Features

✅ **GitHub MCP Integration** - Loads and uses GitHub MCP server tools  
✅ **Claude AI** - Uses Claude 3.5 Sonnet as the LLM  
✅ **Multi-turn Chat** - Terminal-based interactive chat with conversation history  
✅ **Tool Execution** - Automatically executes tools when Claude decides to use them  
✅ **Progress Updates** - Shows real-time progress in terminal  
✅ **Permission Handling** - Asks for user permission before sensitive actions  

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements_poc.txt
```

### 2. Set Environment Variables

Create a `.env` file in the project root:

```env
GITHUB_PERSONAL_ACCESS_TOKEN=your_github_token_here
CLAUDE_KEY=your_anthropic_api_key_here
```

**Important Notes:**
- The GitHub MCP server now uses `GITHUB_PERSONAL_ACCESS_TOKEN` (not `GITHUB_ACCESS_TOKEN`)
- The POC supports both variable names for backward compatibility

**Get your tokens:**
- GitHub Token: https://github.com/settings/personal-access-tokens/new (needs repo access)
- Claude API Key: https://console.anthropic.com/

### 3. Choose Your GitHub MCP Server Method

The POC supports multiple ways to run the GitHub MCP server:

#### Option A: NPX (Default - No Docker Required)
Already configured in the POC. Just run it!

#### Option B: Docker (Latest Recommended)
1. Install Docker: https://www.docker.com/
2. Edit `iris_poc.py` and uncomment the Docker configuration (lines ~46-56)
3. Comment out the NPX configuration

#### Option C: Binary (Advanced)
1. Download from: https://github.com/github/github-mcp-server/releases
2. Add to your PATH
3. Edit `iris_poc.py` and uncomment the Binary configuration


## Usage

Run the POC:

```bash
python iris_poc.py
```

### Example Commands

Once running, try these commands:

```
You: List all my repositories

You: Create a new issue in owner/repo titled "Bug fix" with description "Fix the login bug"

You: Show me the contents of README.md in owner/repo

You: quit
```

### Terminal Commands

- **Type your message** - Chat with Iris
- **`quit` or `exit`** - End the session
- **`clear`** - Clear conversation history
- **`history`** - View full conversation history

## How It Works

1. **Initialization**: Loads GitHub MCP server and fetches available tools
2. **Chat Loop**: Accepts user input in terminal
3. **Claude Processing**: Sends message to Claude with available tools
4. **Tool Execution**: When Claude decides to use a tool, it's executed via MCP
5. **Progress Updates**: Shows what's happening in real-time
6. **Multi-turn**: Continues conversation with context from previous messages

## Architecture Comparison

### Original Iris Backend
- FastAPI web server
- WebSocket communication
- Multiple files (api.py, mcp_client.py, test.py, etc.)
- Browser automation support
- Phone call integration
- Code diff viewer

### Iris POC (Simplified)
- Single Python file (`iris_poc.py`)
- Terminal-based interaction
- GitHub MCP only
- Core functionality: chat + tool execution
- ~300 lines of code

## Limitations

This POC focuses on core functionality and excludes:
- Web interface (uses terminal instead)
- Browser automation
- Phone call integration
- Code diff visualization
- Multiple MCP servers (only GitHub)

## Extending the POC

To add more MCP servers, modify the `initialize_github_mcp()` method to load additional servers and merge their tools into `self.mcp_tools`.

## Troubleshooting

**Error: "GITHUB_ACCESS_TOKEN not set"**
- Make sure you have a `.env` file with your tokens

**Error: "npx command not found"**
- Install Node.js from https://nodejs.org/

**Error: "Failed to initialize GitHub MCP"**
- Check your GitHub token has the right permissions
- Ensure Node.js is installed and `npx` is in your PATH

## License

Same as the original Iris project.
