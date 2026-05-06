import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv('LANGSMITH_API_KEY')
if not api_key:
    print("No LANGSMITH_API_KEY found")
    exit(1)

try:
    from langsmith import Client
    client = Client(api_key=api_key)

    # Get recent runs from the project
    runs = list(client.list_runs(project_name='multi-agent-research-lab', limit=20))

    # Filter for baseline and multi-agent runs
    baseline_runs = [r for r in runs if 'baseline' in r.name.lower()]
    multi_agent_runs = [r for r in runs if 'multi-agent' in r.name.lower() or 'multi_agent' in r.name.lower()]

    print("=== BASELINE RUNS ===")
    for run in baseline_runs[:3]:  # Latest 3
        print(f"Name: {run.name}")
        print(f"ID: {run.id}")
        print(f"Start: {run.start_time}")
        print(f"End: {run.end_time}")
        print(f"Duration: {(run.end_time - run.start_time).total_seconds() if run.end_time else 'N/A'}s")
        print(f"Inputs: {run.inputs}")
        print(f"Outputs: {run.outputs}")
        print("---")

    print("\n=== MULTI-AGENT RUNS ===")
    for run in multi_agent_runs[:3]:  # Latest 3
        print(f"Name: {run.name}")
        print(f"ID: {run.id}")
        print(f"Start: {run.start_time}")
        print(f"End: {run.end_time}")
        print(f"Duration: {(run.end_time - run.start_time).total_seconds() if run.end_time else 'N/A'}s")
        print(f"Inputs: {run.inputs}")
        print(f"Outputs: {run.outputs}")
        print("---")

except Exception as e:
    print(f"Error: {e}")