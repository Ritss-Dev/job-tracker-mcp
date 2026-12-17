from fastmcp import FastMCP

# Initialize the FastMCP server for tracking job applications.
mcp = FastMCP("job-tracker")

# Store job applications in a plain in-memory list for now.
applications: list[dict] = []


@mcp.tool()
def add_application(company: str, role: str, status: str = "applied") -> dict:
    """Add a new job application and return it."""
    # Assign a sequential integer ID starting at 1.
    application = {
        "id": len(applications) + 1,
        "company": company,
        "role": role,
        "status": status,
    }
    # Append the new application to the in-memory list.
    applications.append(application)
    return application


if __name__ == "__main__":
    # Start the MCP server.
    mcp.run()
