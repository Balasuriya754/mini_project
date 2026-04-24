# MCP Server Integration with Open WebUI

This project integrates an MCP (Model Context Protocol) server with Open WebUI to provide various tools, including email automation capabilities.

## Components

1. **MCP Server** (`mcp_server.py`): Runs on port 5001, provides various tools including email automation
2. **Open WebUI**: Runs on port 5000 (container port 8080), connects to Ollama
3. **Tool Registration**: Automatically registers MCP tools with Open WebUI

## Email Automation Tools

The MCP server provides the following email automation tools:

### `/email_send`
- Send emails autonomously
- Parameters: `to`, `subject`, `body`
- Example usage: Send automated notifications, reports, etc.

### `/email_check_inbox`
- Check latest emails in the inbox
- Parameter: `count` (number of recent emails to fetch)
- Example usage: Monitor incoming emails, automate responses

## Setup Instructions

### 1. Start Services
```bash
# Start both MCP server and Open WebUI
docker-compose up -d
python mcp_server.py
```

### 2. Register Tools
After starting both services, register the tools with Open WebUI:
```bash
python register_tools.py
```

### 3. Manual Registration (Alternative)
If automatic registration fails:
1. Go to Open WebUI Settings > Tools
2. Click "Add Tool"
3. Enter the URL: `http://host.docker.internal:5001/openapi.json`
   - Or paste the entire OpenAPI spec from `http://localhost:5001/openapi.json`

## Configuration

Configuration is managed through:
- `config.py`: Python configuration file
- `.env`: Environment variables (highest priority)
- Default values in code (fallback)

### Email Configuration
Edit the `.env` file to update your email settings:
```
EMAIL_USER=your_email@gmail.com
EMAIL_PASS=your_app_password
```

**Important**: Use Gmail App Passwords for authentication, not your regular password.

## Security Considerations

1. Store credentials securely in `.env` file (gitignored)
2. Use Gmail App Passwords instead of regular passwords
3. Enable 2FA on your Gmail account
4. Limit permissions of the App Password

## Troubleshooting

### Tools Not Appearing in Open WebUI
1. Verify MCP server is running: `http://localhost:5001/openapi.json`
2. Check network connectivity between containers
3. Verify the URL `http://host.docker.internal:5001/openapi.json` is accessible from Open WebUI container
4. Manually register the tool via Open WebUI interface

### Email Authentication Issues
1. Confirm your Gmail account has 2FA enabled
2. Generate a valid App Password
3. Use the App Password in the configuration
4. Check if your IP is whitelisted by Gmail

### Docker Network Issues
If Open WebUI can't reach the MCP server:
1. Use `host.docker.internal` from within the container to reach the host
2. Verify the MCP server is bound to `0.0.0.0` (not localhost only)
3. Check firewall settings on your host machine

## Usage Examples

Once registered, you can use the email tools in Open WebUI:
- "Send an email to example@email.com with subject 'Test' and body 'Hello World'"
- "Check my latest 5 emails"
- "Send a report to admin@company.com"

## Development

To add new tools:
1. Implement the endpoint in `mcp_server.py`
2. Add the OpenAPI specification for the endpoint
3. Restart the server
4. Re-register tools with Open WebUI