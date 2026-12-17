from datetime import date, timedelta
from fastmcp import FastMCP

# Initialize the FastMCP server for tracking job applications.
mcp = FastMCP("job-tracker")

# Store job applications in a plain in-memory list for now.
applications: list[dict] = []

# Allowed values for an application's status.
ALLOWED_STATUSES = ["applied", "interview", "offer", "rejected"]


@mcp.tool()
def add_application(company: str, role: str, status: str = "applied") -> dict:
    """Add a new job application and return it."""
    # Assign a sequential integer ID starting at 1, and record today's date.
    application = {
        "id": len(applications) + 1,
        "company": company,
        "role": role,
        "status": status,
        "applied_on": date.today().isoformat(),
    }
    # Append the new application to the in-memory list.
    applications.append(application)
    return application


@mcp.tool()
def list_applications() -> list[dict]:
    """Return all applications as a list of dicts."""
    # Return the current in-memory list of job applications.
    return applications


@mcp.tool()
def update_status(application_id: int, status: str) -> dict:
    """Change the status of one application."""
    # Reject statuses outside the allowed set.
    if status not in ALLOWED_STATUSES:
        return {"error": f"Status must be one of: {', '.join(ALLOWED_STATUSES)}"}

    # Find the application by ID and update its status in place.
    for app in applications:
        if app["id"] == application_id:
            app["status"] = status
            return app

    return {"error": f"No application with id {application_id}"}


@mcp.tool()
def stale_applications(days: int = 7) -> list[dict]:
    """Return applications still waiting (applied or interview) for more than `days` days."""
    # Work out the cutoff date: anything applied before this is stale.
    cutoff = date.today() - timedelta(days=days)
    results = []
    for app in applications:
        applied_on = date.fromisoformat(app["applied_on"])
        if app["status"] in ("applied", "interview") and applied_on < cutoff:
            results.append(app)
    return results


if __name__ == "__main__":
    # Start the MCP server.
    mcp.run()