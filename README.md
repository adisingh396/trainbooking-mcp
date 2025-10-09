# Train Info MCP Server

This project is a local MCP (Modular Capability Provider) server that integrates with the Claude Desktop app to provide real-time train information and booking functionalities. It uses a set of local APIs to fetch live data, search for trains, and generate ticket images.

### Features

*   **Live Train Status:** Get the real-time location and status of a specific train.
*   **Keyword Train Search:** Find trains using a single keyword (e.g., "Shatabdi" or a city name) if you don't know the exact train name.
*   **Ticket Availability Search:** Search for available trains between two stations on a given date. (This requires a one-time OTP verification with your phone number to create a session).
*   **Ticket Generation:** Creates a basic ticket image with booking details and provides a temporary link to it.
*   **Caching:** Uses Redis (if available) to cache API responses for faster subsequent requests.

### Setup

Follow these steps to get the project configured and ready to run.

#### 1. Prerequisites

*   Python 3.8+
*   `uv` (Python package installer). If not installed: `pip install uv`
*   Redis (Optional, for caching).

#### 2. File Structure

Ensure your project contains the three provided Python scripts:
*   `main.py` (The main MCP server)
*   `livedata.py` (FastAPI server for live train status)
*   `ticket_api.py` (FastAPI server for ticket search and OTP, using the scraping code)

#### 3. Install Dependencies

In your project's root directory, run the following command to install the required Python packages:

```bash
uv pip install -r pyproject.toml
```

#### 4. Configure Claude Desktop

You need to tell the Claude app where to find your local MCP server.

First, open the Claude configuration file. If you have VS Code installed, use the appropriate command below:

*   **Windows (PowerShell):**
    ```powershell
    code $env:AppData\Claude\claude_desktop_config.json
    ```

*   **macOS / Linux:**
    ```bash
    code ~/Library/Application\ Support/Claude/claude_desktop_config.json
    ```

Next, add the following JSON configuration. Make sure to replace the placeholder path with the **absolute path** to your project folder.

```json
{
  "mcpServers": {
    "weather": {
      "command": "uv",
      "args": [
        "--directory",
        "/ABSOLUTE/PATH/TO/PARENT/FOLDER/traininfo",
        "run",
        "main.py"
      ]
    }
  }
}
```
**Note:** The name `"weather"` is how you'll invoke the tool, but Claude will often use it automatically when your query is relevant.

### Running the Project

You will need to run three processes in separate terminals.

1.  **Start Redis Server (Optional)**
    If you have Redis installed and want to enable caching, start the Redis server.
    ```bash
    redis-server
    ```

2.  **Start the API Servers**
    These two FastAPI servers provide the data for the main MCP.
    *   **Terminal 1 (Live Data):**
        ```bash
        uvicorn livedata:app --port 8000
        ```
    *   **Terminal 2 (Ticket Search):**
        ```bash
        uvicorn ticket_api:app --port 6969
        ```

3.  **Start the MCP Server**
    *   **Terminal 3 (Main Server):**
        ```bash
        python main.py
        ```

### Usage

With all servers running, you can now query Claude directly in the desktop app. Claude will automatically detect when to use the train tools, so you often don't need to use the `@weather` tag.

**Example Prompts:**

> "What is the live status of the Tejas Express?"

> "Find trains from LKO to GZB for tomorrow's date, 29-09-2025"

> "Book a ticket for Aditya (19m) and Shikhar (16m) on Tejas Express from Lucknow to Ghaziabad, date 24 oct 2025, ac class"