# Makers Studio Agent

An AI-powered Notion integration that automatically generates daily task recommendations based on venue and lead data.

## Overview

The Makers Studio Agent is a Python script that:
1. Fetches venue and lead data from a Notion CRM
2. Uses OpenAI (gpt-3.5-turbo) to generate intelligent task recommendations
3. Automatically creates tasks in Notion with priority, area, and due date
4. Writes an AI brief summarizing priorities, risks, and proposed actions

Built for The Makers Studio to streamline task management and prioritization.

## Features

- **Daily Execution Guard**: Runs only once per day to prevent duplicate operations
- **Notion API v2**: Uses modern data source API (2025-09-03)
- **OpenAI Integration**: Chat completions for intelligent task generation
- **Automatic Task Creation**: Creates tasks with proper status, priority, and assignment
- **AI Brief Generation**: Writes daily summaries to your AI Briefs database

## Requirements

- Python 3.9+
- Notion account with integration token
- OpenAI API key with available credits
- Three Notion databases: Venues & Leads CRM, Tasks, and AI Briefs (optional)

## Installation

1. Clone the repository:
```bash
git clone https://github.com/jksangha/makers-studio-agent.git
cd makers-studio-agent
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file in the root directory:
```bash
NOTION_TOKEN=your_notion_integration_token
OPENAI_API_KEY=your_openai_api_key
TASKS_DB_ID=your_tasks_database_id
VENUES_DB_ID=your_venues_database_id
AI_BRIEFS_DB_ID=your_ai_briefs_database_id
```

## Setup

### Notion Integration
1. Create a [Notion integration](https://www.notion.so/my-integrations)
2. Copy the internal integration token
3. Share your Notion databases with the integration
4. Get database IDs from the Notion database URLs (the UUID part)

### OpenAI
1. Create an account at [OpenAI](https://platform.openai.com)
2. Generate an API key
3. Ensure you have credits available

### Notion Databases

#### Venues & Leads CRM
Required properties:
- **Name** (title)
- **Type** (select): school, farm, hall, agent, unit
- **Status** (status): to contact, contacted, follow-up, no, yes
- **Last contact date** (date)
- **Next action** (rich text)
- **Notes** (rich text)
- **Contact name** (rich text)
- **Location** (rich text)

#### Tasks
Required properties:
- **Name** (title)
- **Status** (status): Backlog, Next, Doing, Done
- **Area** (select): Marketing, Venues, Ops, Finance, Product
- **Priority** (select): P0, P1, P2
- **Due date** (date)
- **Owner** (rich text)
- **Source** (select): AI, You
- **Notes** (rich text)
- **Link** (url)

#### AI Briefs (Optional)
Required properties:
- **Summary** (title)
- **Date** (date)
- **Top 5 priorities** (rich text)
- **Risks/blocks** (rich text)
- **Proposed tasks** (relation to Tasks)

## Usage

Run the agent manually:
```bash
python notion_agent.py
```

Or schedule it to run daily using cron:
```bash
0 9 * * * cd /path/to/makers-studio-agent && python notion_agent.py
```

The script will:
1. Check if it has already run today (using `.last_run` flag)
2. Fetch venues from the Venues & Leads CRM
3. Send venue data to OpenAI for analysis
4. Create recommended tasks in the Tasks database
5. Write an AI brief to the AI Briefs database
6. Exit

## Architecture

### `resolve_primary_data_source_id(database_id)`
Converts Notion database IDs to data source IDs using the new Notion API structure.

### `fetch_venues(limit=50)`
Queries the Venues & Leads CRM data source and extracts key fields.

### `create_task(title, area, priority, due_days, notes, source)`
Creates a new task page in the Tasks database with specified properties.

### `write_ai_brief(summary, priorities, risks, task_suggestions)`
Creates an AI brief page summarizing the agent's analysis and recommendations.

### `run_agent()`
Main orchestration function that:
1. Fetches venues
2. Sends data to OpenAI with context about The Makers Studio
3. Parses the JSON response
4. Creates tasks and writes an AI brief

## API Compatibility

- **Notion API**: v2025-09-03 (data sources)
- **OpenAI API**: v1.0+ (chat completions)
- **notion-client**: 2.7.0+

## Troubleshooting

### "No data_sources found"
Ensure your Notion integration is shared with all three databases. Go to database settings and add your integration.

### "Name is not a property"
Check that your Notion database properties match exactly. The agent uses title properties for "Name" and "Summary".

### API Key errors
- Verify `NOTION_TOKEN` and `OPENAI_API_KEY` in `.env`
- Check that the Notion token has database read/write permissions
- Ensure OpenAI account has available credits

### Already ran today
Delete the `.last_run` file to bypass the daily guard: `rm .last_run`

## Contributing

Contributions welcome! Please open an issue or pull request.

## License

MIT

## Author

Created for The Makers Studio by Jassis Sangha
