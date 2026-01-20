import os
import json
from datetime import datetime, timedelta

from dotenv import load_dotenv
from notion_client import Client as NotionClient
from openai import OpenAI

import datetime

# simple guard: only allow one run per day
today = datetime.date.today().isoformat()
flag_file = ".last_run"

if os.path.exists(flag_file):
    with open(flag_file) as f:
        if f.read().strip() == today:
            print("Agent already ran today. Exiting.")
            exit(0)

with open(flag_file, "w") as f:
    f.write(today)


load_dotenv()

NOTION_TOKEN = os.environ["NOTION_TOKEN"]
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]

# These are DATABASE IDs from the Notion URL (keep as-is in .env)
TASKS_DB_ID = os.environ["TASKS_DB_ID"]
VENUES_DB_ID = os.environ["VENUES_DB_ID"]
AI_BRIEFS_DB_ID = os.environ.get("AI_BRIEFS_DB_ID")

client = OpenAI(api_key=OPENAI_API_KEY)
notion = NotionClient(auth=NOTION_TOKEN)


def resolve_primary_data_source_id(database_id: str) -> str:
    """
    Notion API (2025-09-03) splits 'database' and 'data sources'.
    We keep database IDs in .env and discover the primary data_source_id here.
    """
    print(f"Resolving database_id {database_id}")
    db_obj = notion.request(
        method="GET",
        path=f"databases/{database_id}",
    )
    print(f"Database object: {db_obj}")

    data_sources = db_obj.get("data_sources") or []
    if not data_sources:
        raise RuntimeError(
            f"No data_sources found for database_id={database_id}. "
            f"Make sure the database is shared with your integration."
        )

    # Most people will just use the first (primary) data source
    ds_id = data_sources[0]["id"]
    print(f"Using data_source_id {ds_id}")
    
    # Retrieve the data_source to check properties
    ds_obj = notion.data_sources.retrieve(data_source_id=ds_id)
    print(f"Data source properties: {ds_obj.get('properties', {})}")
    
    return ds_id


def fetch_venues(limit: int = 50):
    """Pull key fields from your Venues & Leads CRM."""
    venues_ds_id = resolve_primary_data_source_id(VENUES_DB_ID)

    resp = notion.data_sources.query(
        data_source_id=venues_ds_id,
        page_size=limit,
    )

    venues = []

    def get_title(prop):
        t = (prop or {}).get("title", [])
        return "".join([x["plain_text"] for x in t]) if t else ""

    def get_select(prop):
        return ((prop or {}).get("select") or {}).get("name")

    def get_rich(prop):
        r = (prop or {}).get("rich_text", [])
        return "".join([x["plain_text"] for x in r]) if r else ""

    def get_date(prop):
        d = (prop or {}).get("date")
        return d["start"] if d else None

    for page in resp.get("results", []):
        props = page.get("properties", {})
        venues.append(
            {
                "id": page.get("id"),
                "name": get_title(props.get("Name")),
                "type": get_select(props.get("Type")),
                "status": get_select(props.get("Status")),
                "next_action": get_rich(props.get("Next action")) or "",
                "last_contact": get_date(props.get("Last contact date")),
                "notes": get_rich(props.get("Notes")) or "",
            }
        )

    return venues


def create_task(title, area, priority="P1", due_days=7, notes="", source="AI"):
    tasks_ds_id = resolve_primary_data_source_id(TASKS_DB_ID)
    print(f"Resolved TASKS_DB_ID {TASKS_DB_ID} to data_source_id {tasks_ds_id}")
    due = (datetime.utcnow() + timedelta(days=due_days)).date().isoformat()

    notion.pages.create(
        parent={"data_source_id": tasks_ds_id},
        properties={
            "Name": {"title": [{"text": {"content": title}}]},
            "Status": {"status": {"name": "Next"}},
            "Area": {"select": {"name": area}},
            "Priority": {"select": {"name": priority}},
            "Due date": {"date": {"start": due}},
            "Owner": {"rich_text": [{"text": {"content": "You"}}]},
            "Source": {"select": {"name": source}},
            "Notes": {"rich_text": [{"text": {"content": notes[:2000]}}]},
        },
    )


def write_ai_brief(summary, priorities, risks, task_suggestions):
    """Optional: write to AI Briefs database if you created it."""
    if not AI_BRIEFS_DB_ID:
        return

    briefs_ds_id = resolve_primary_data_source_id(AI_BRIEFS_DB_ID)

    today = datetime.utcnow().date().isoformat()
    content = (
        f"Summary:\n{summary}\n\n"
        f"Top priorities:\n- " + "\n- ".join(priorities) + "\n\n"
        f"Risks/blocks:\n- " + "\n- ".join(risks) + "\n\n"
        f"Proposed tasks:\n- " + "\n- ".join(task_suggestions)
    )

    notion.pages.create(
        parent={"data_source_id": briefs_ds_id},
        properties={
            "Summary": {"title": [{"text": {"content": f"AI Brief — {today}"}}]},
            "Date": {"date": {"start": today}},
        },
        children=[
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [
                        {"type": "text", "text": {"content": content[:1900]}}
                    ]
                },
            }
        ],
    )


def run_agent():
    venues = fetch_venues()

    prompt = f"""
You are the operating agent for The Makers Studio.
Your job: propose the next best tasks for the founder.

Context:
- Founder is solo during trial.
- Focus: secure trial venue, grow mailing list, launch landing page, schedule sessions, outreach to schools/venues.

Venues CRM records:
{json.dumps(venues, indent=2)}

Output strict JSON with keys:
- summary (string)
- top_priorities (array of 5 strings)
- risks (array of up to 5 strings)
- tasks (array of objects with fields:
  title, area(one of Marketing/Venues/Ops/Finance/Product), priority(P0/P1/P2), due_days(int), notes)
"""

    resp = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}],
    )

    output_text = resp.choices[0].message.content
    data = json.loads(output_text)

    for t in data.get("tasks", []):
        create_task(
            title=t["title"],
            area=t["area"],
            priority=t.get("priority", "P1"),
            due_days=int(t.get("due_days", 7)),
            notes=t.get("notes", ""),
        )

    write_ai_brief(
        summary=data.get("summary", ""),
        priorities=data.get("top_priorities", []),
        risks=data.get("risks", []),
        task_suggestions=[t["title"] for t in data.get("tasks", [])],
    )

    print("✅ Agent run complete. Tasks created:", len(data.get("tasks", [])))


if __name__ == "__main__":
    run_agent()
