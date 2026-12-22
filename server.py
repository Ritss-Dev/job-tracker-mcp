import os
from datetime import date, timedelta

import psycopg
from psycopg.rows import dict_row
from fastmcp import FastMCP

# Initialize the FastMCP server for tracking job applications.
mcp = FastMCP("job-tracker")

# Read the database connection string from the environment, so the password isn't in the code.
DATABASE_URL = os.environ["DATABASE_URL"]

# Allowed values for an application's status.
ALLOWED_STATUSES = ["applied", "interview", "offer", "rejected"]


def get_conn():
    # Open a connection that returns each row as a dict.
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def init_db():
    # Create the applications table if it doesn't exist yet.
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id SERIAL PRIMARY KEY,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                status TEXT NOT NULL,
                applied_on DATE NOT NULL
            )
        """)


def to_dict(row):
    # Convert a database row to a plain dict, with the date as an ISO string.
    row = dict(row)
    row["applied_on"] = row["applied_on"].isoformat()
    return row


# Make sure the table exists when the server loads.
init_db()


@mcp.tool()
def add_application(company: str, role: str, status: str = "applied") -> dict:
    """Add a new job application and return it."""
    # Insert the row and get it back, including its generated id.
    with get_conn() as conn:
        row = conn.execute(
            "INSERT INTO applications (company, role, status, applied_on) "
            "VALUES (%s, %s, %s, %s) RETURNING *",
            (company, role, status, date.today()),
        ).fetchone()
    return to_dict(row)


@mcp.tool()
def list_applications() -> list[dict]:
    """Return all applications as a list of dicts."""
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM applications ORDER BY id").fetchall()
    return [to_dict(r) for r in rows]


@mcp.tool()
def update_status(application_id: int, status: str) -> dict:
    """Change the status of one application."""
    # Reject statuses outside the allowed set.
    if status not in ALLOWED_STATUSES:
        return {"error": f"Status must be one of: {', '.join(ALLOWED_STATUSES)}"}

    # Update the row and return it, or report that the id doesn't exist.
    with get_conn() as conn:
        row = conn.execute(
            "UPDATE applications SET status = %s WHERE id = %s RETURNING *",
            (status, application_id),
        ).fetchone()
    if row is None:
        return {"error": f"No application with id {application_id}"}
    return to_dict(row)

@mcp.tool()
def delete_application(application_id: int) -> dict:
    """Delete one application by id."""
    # Delete the row and return it, or report that the id doesn't exist.
    with get_conn() as conn:
        row = conn.execute(
            "DELETE FROM applications WHERE id = %s RETURNING *",
            (application_id,),
        ).fetchone()
    if row is None:
        return {"error": f"No application with id {application_id}"}
    return {"deleted": to_dict(row)}

@mcp.tool()
def stale_applications(days: int = 7) -> list[dict]:
    """Return applications still waiting (applied or interview) for more than `days` days."""
    # Anything applied before this date is stale.
    cutoff = date.today() - timedelta(days=days)
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM applications "
            "WHERE status IN ('applied', 'interview') AND applied_on < %s "
            "ORDER BY id",
            (cutoff,),
        ).fetchall()
    return [to_dict(r) for r in rows]


@mcp.tool()
def search_applications(company: str = "", status: str = "") -> list[dict]:
    """Find applications by company name (partial match) and/or status. Leave a field empty to skip it."""
    # Reject statuses outside the allowed set.
    if status and status not in ALLOWED_STATUSES:
        return [{"error": f"Status must be one of: {', '.join(ALLOWED_STATUSES)}"}]

    # Build the query from whichever filters were given.
    conditions = []
    params = []
    if company:
        conditions.append("company ILIKE %s")
        params.append(f"%{company}%")
    if status:
        conditions.append("status = %s")
        params.append(status)

    query = "SELECT * FROM applications"
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY id"

    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    return [to_dict(r) for r in rows]


@mcp.tool()
def weekly_summary(days: int = 7) -> dict:
    """Summarize applications: totals by status, new applications in the last N days, and stale ones."""
    # Anything applied on or after this date counts as recent.
    cutoff = date.today() - timedelta(days=days)
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) AS n FROM applications").fetchone()["n"]
        by_status_rows = conn.execute(
            "SELECT status, COUNT(*) AS n FROM applications GROUP BY status ORDER BY status"
        ).fetchall()
        new_rows = conn.execute(
            "SELECT * FROM applications WHERE applied_on >= %s ORDER BY id",
            (cutoff,),
        ).fetchall()
        stale_count = conn.execute(
            "SELECT COUNT(*) AS n FROM applications "
            "WHERE status IN ('applied', 'interview') AND applied_on < %s",
            (cutoff,),
        ).fetchone()["n"]
    return {
        "period_days": days,
        "total_applications": total,
        "by_status": {r["status"]: r["n"] for r in by_status_rows},
        "new_in_period": [to_dict(r) for r in new_rows],
        "stale_count": stale_count,
    }

    
if __name__ == "__main__":
    # Start the MCP server.
    mcp.run()