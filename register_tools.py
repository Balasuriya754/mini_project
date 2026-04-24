import requests
import json
import os

def register_mcp_tools():
    """
    Register the MCP server tools with Open WebUI
    """
    # The Open WebUI API endpoint for tools
    open_webui_base_url = "http://localhost:5000"

    # The OpenAPI spec URL of your MCP server
    mcp_openapi_url = "http://localhost:5001/openapi.json"

    try:
        # Get the OpenAPI spec from your MCP server
        print("[INFO] Fetching OpenAPI spec from MCP server...")
        response = requests.get(mcp_openapi_url)
        openapi_spec = response.json()

        # Prepare the tool registration payload
        tool_registration = {
            "name": openapi_spec.get("info", {}).get("title", "AI MCP Server"),
            "description": openapi_spec.get("info", {}).get("description", "AI MCP Server for various operations"),
            "specification": openapi_spec,
            "is_visible": True,
            "is_restricted": False
        }

        # Attempt to register with Open WebUI
        print("[INFO] Attempting to register tools with Open WebUI...")
        headers = {
            "Content-Type": "application/json"
        }

        # Note: This assumes Open WebUI has an API endpoint for tool registration
        # You may need to adjust this based on your specific Open WebUI version
        registration_response = requests.post(
            f"{open_webui_base_url}/api/v1/tools",
            headers=headers,
            json=tool_registration
        )

        if registration_response.status_code in [200, 201]:
            print("[SUCCESS] Tools registered successfully!")
            print(f"Response: {registration_response.json()}")
        else:
            print(f"[WARNING] Registration failed with status {registration_response.status_code}")
            print(f"Response: {registration_response.text}")

    except requests.exceptions.ConnectionError:
        print("[ERROR] Could not connect to Open WebUI at http://localhost:5000")
        print("Make sure Open WebUI is running before registering tools.")
    except Exception as e:
        print(f"[ERROR] Error registering tools: {str(e)}")

def start_mcp_server():
    """
    Start the MCP server in a subprocess
    """
    import subprocess
    import sys

    print("[INFO] Starting MCP server on port 5001...")
    try:
        # Start the server as a subprocess
        process = subprocess.Popen([sys.executable, "mcp_server.py"])
        print("[SUCCESS] MCP server started successfully!")
        return process
    except Exception as e:
        print(f"[ERROR] Error starting MCP server: {str(e)}")
        return None

def main():
    print("[MCP] MCP Server & Tool Registration Script")
    print("=" * 50)

    # Start the MCP server
    server_process = start_mcp_server()

    # Wait a moment for the server to start
    import time
    time.sleep(3)

    # Register tools with Open WebUI
    register_mcp_tools()

    print("\n[INFO] Manual registration instructions:")
    print("- If automatic registration failed, you can manually add the tool in Open WebUI:")
    print("- Go to Settings > Tools > Add Tool")
    print("- Enter URL: http://host.docker.internal:5001/openapi.json")
    print("- Or paste the entire OpenAPI spec from http://localhost:5001/openapi.json")

if __name__ == "__main__":
    main()