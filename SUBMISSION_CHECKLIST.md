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
| Installation and execution | Locally exercised | Python environment, PostgreSQL, API, Streamlit, corpus indexing and account flows were run in the preparation environment |
| Application demonstration | Visual draft prepared; final speaking video pending | Follow docs/DEMO_VIDEO_SCRIPT.md; record the members' own speaking segments |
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
- Repeat the local run-through on the intended submission machine; runtime and model downloads can vary by machine.
- Review answers against the cited brochure passages. Retrieval and source attribution were confirmed, but the local model gave incorrect answers to some brochure-specific questions.

## Exclusion review
The submission branch omits tests, evaluation/MLflow/RAGAS material, GitHub workflows, Docker/Compose, deployment scripts, monitoring dashboards, archived snapshots, and deployment/test reports. Keep runtime application dependencies even when they are also used by developer tooling.
