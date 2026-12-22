# Job Tracker MCP Server

An MCP (Model Context Protocol) server that lets Claude track your job applications. Built with Python, FastMCP and PostgreSQL. Ask Claude things like "Add an application to Google for Python Developer" or "List my applications" and the data is saved in your own database.

## Features

- Add a job application (company, role, applied date)
- List all applications
- Update an application's status, with validation (invalid statuses are rejected)
- Find stale applications (still `applied` or `interview` after N days, default 7)
- Data is stored in PostgreSQL, so it survives restarts

## Tools

| Tool | What it does |
|------|--------------|
| `add_application` | Adds a new application. Default status is `applied`, with today's date. |
| `list_applications` | Returns all tracked applications. |
| `update_status` | Changes an application's status. Allowed: `applied`, `interview`, `offer`, `rejected`. |
| `stale_applications` | Lists applications still waiting (`applied` or `interview`) for more than `days` days. Default is 7. |

## Tech stack

- Python 3.13
- FastMCP
- PostgreSQL 16
- Claude Desktop as the MCP client

## Setup

1. Clone the repo and create a virtual environment:

   ```bash
   git clone https://github.com/Ritss-Dev/job-tracker-mcp.git
   cd job-tracker-mcp
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   pip install -r requirements.txt
   ```

2. Create a PostgreSQL database named `job_tracker`.

3. Set the connection string as an environment variable (never commit it):

   ```
   DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/job_tracker
   ```

## Connect to Claude Desktop

Open Claude Desktop, go to Settings, Desktop app, Extensions, Edit config, and add this to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "job-tracker": {
      "command": "C:\\path\\to\\job-tracker-mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\job-tracker-mcp\\server.py"],
      "env": {
        "DATABASE_URL": "postgresql://USER:PASSWORD@localhost:5432/job_tracker"
      }
    }
  }
}
```

Fully quit Claude from the system tray and reopen it. `job-tracker` should appear under Local MCP servers with a Running status.

## Try it

In a new Claude chat:

```
Add an application to Google, for the role Python Developer
List my applications
Update the status of application 1 to interview
```

## Security notes

- Keep database credentials in environment variables or a local `.env` file. Both are listed in `.gitignore`.
- Never commit `claude_desktop_config.json`, since it contains your database password.

## Roadmap

- Delete an application
- Search and filter by company or status
- Weekly summary of applications

## Tools

- `add_application(company, role, status="applied")`: add a new application
- `list_applications()`: list all applications
- `search_applications(company="", status="")`: filter by partial company name and/or status
- `update_status(application_id, status)`: change an application's status
- `delete_application(application_id)`: delete an application
- `stale_applications(days=7)`: applications still at applied or interview after N days
- `weekly_summary(days=7)`: totals by status, new applications, and stale count