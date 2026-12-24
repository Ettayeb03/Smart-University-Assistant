# Submission Checklist

## Professor requirements

| Requirement | Status | Evidence / next action |
|---|---|---|
| Complete English README | Prepared | README.md; verify instructions against the group's machine |
| Technologies and frameworks | Prepared from repository files | README.md |
| Individual contributions | Needs group confirmation | Recent commit evidence is incomplete; confirm individual responsibilities |
| Complete source code | Prepared on submission branch | Inspect branch contents and download the source archive |
| Required resources and dependencies | Documented | requirements.txt, corpus and model setup instructions |
| Configuration | Prepared | Copy .env.example to .env and set local values |
| Installation and execution | Documented, not locally exercised here | Follow README on a machine with Python, PostgreSQL and Ollama |
| Application demonstration | Pending live recording | Follow docs/DEMO_VIDEO_SCRIPT.md |
| Each member speaks in video | Pending | Record both script durations as suitable |
| External video link | Pending | Upload to Google Drive and paste an accessible link |
| No test or deployment components | Prepared on branch | Verify exclusions in branch tree |

## Human actions still required
- Confirm the current group number.
- Confirm whether the professor approved a topic change, if applicable.
- Confirm the maximum allowed video duration.
- Confirm each member's contributions, especially Ilyass Sekouni and application ownership.
- Record the video and ensure all three members participate.
- Upload the video to Google Drive and grant the professor viewer access without an access request.
- Add the final video URL to README.md.
- Submit the deliverables through Google Classroom.
- Perform the local run-through on the intended submission machine. The current preparation environment could not clone the repository or run the app.

## Exclusion review
The submission branch should omit tests, evaluation/MLflow/RAGAS material, GitHub workflows, Docker/Compose, deployment scripts, monitoring dashboards, archived snapshots, and deployment/test reports. Keep runtime application dependencies even when they are also used by developer tooling.
