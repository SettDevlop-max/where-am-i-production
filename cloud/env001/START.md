Use the existing checkout in /workspace/where-am-i-production. Each task is isolated. Do not create a Git worktree unless explicitly requested. Read AGENTS.md and cloud/env001/README.md. No server or standalone bpy installation is required. In Bash, verify the snapshot with:

```bash
cd /workspace/where-am-i-production
bash cloud/env001/setup.sh && bash cloud/env001/smoke.sh
```

Require exit 0 and a fresh result.json with PASS in the printed ENV-001 directory. Verify Cycles CPU, scene reopen, 1920x1080 PNG and ffprobe H.264 24/1 with two decoded frames. Report GPU separately. Keep failed evidence. Do not commit renders or overwrite historical evidence. Do not start heavy renders. Before production work, verify private Drive access and read the latest START_HERE, MASTER_STATE and checkpoint per AGENTS.md. If unavailable report the blocker. A local smoke pass does not authorize dependent CGI tests or canon changes.
