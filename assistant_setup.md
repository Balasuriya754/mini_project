# Personal Laptop Assistant Setup

This document describes how to set up an AI assistant that can perform various tasks on your laptop through Open WebUI.

## Overview

Your MCP server already provides extensive capabilities for controlling your laptop. This setup will help you use these capabilities effectively through Open WebUI.

## Capabilities Available

### File Operations
- Create, read, write, move, delete files
- List directory contents
- Get file information
- Create directories

### System Operations  
- Run system commands and scripts
- Execute Python code
- Manage processes (list, kill)
- Launch applications
- Get system information and battery status

### Desktop Automation
- Take screenshots
- Control mouse movements and clicks
- Type text and press keys
- Manage windows (list, focus, resize)
- Clipboard operations

### Email Automation
- Send emails autonomously
- Check inbox for latest emails

### Internet Operations
- Web search
- Web scraping
- Download files

### Additional Features
- Notifications
- Text-to-speech
- OCR (optical character recognition)
- Memory storage and retrieval
- Planning and task management

## Setup Instructions

### 1. Start the MCP Server
```bash
python mcp_server.py
```

### 2. Start Open WebUI
```bash
make up
```

### 3. Register Tools with Open WebUI
```bash
python register_tools.py
```

Or manually add the tool in Open WebUI:
- Go to Settings > Tools > Add Tool
- Enter URL: `http://host.docker.internal:5001/openapi.json`

## Example Commands You Can Use

### File Management
```
"Create a new file called 'todo.txt' on my desktop with a list of tasks"
"Read the contents of 'C:/Users/YourName/Documents/important.txt'"
"Delete the temporary files in Downloads folder"
```

### System Tasks
```
"Run 'dir' command in my home directory"
"Execute a Python script that calculates the sum of numbers 1-100"
"Find all running Chrome processes and terminate them"
```

### Desktop Automation
```
"Take a screenshot of my current screen"
"Open Notepad and type 'Meeting notes: '"
"Resize the Chrome window to 1200x800 pixels"
"Copy the selected text to clipboard and tell me what it says"
```

### Email Tasks
```
"Send an email to john@example.com with subject 'Report' and body 'Please find the monthly report attached.'"
"Check my last 5 emails"
```

### Internet Tasks
```
"Search for the weather forecast in New York"
"Scrape the CNN homepage and summarize the top stories"
"Download the latest Python installer to my desktop"
```

## Security Considerations

⚠️ **Important Security Notes:**
- This assistant has significant control over your system
- Only use with trusted AI models
- Review all commands before execution
- Keep your email credentials secure
- Monitor system activity when using the assistant

## Configuration

Edit your `.env` file to configure:
- Email credentials for email automation
- Any other sensitive information

## Troubleshooting

- If tools don't appear in Open WebUI, verify both services are running
- Check that the MCP server is accessible at `http://host.docker.internal:5001`
- Verify network connectivity between Open WebUI container and host
- Check the server logs for error messages

## Advanced Usage

The assistant can:
- Chain multiple operations together
- Store information in persistent memory
- Create and manage execution plans
- Perform complex workflows combining multiple capabilities