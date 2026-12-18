# WHERE AM I? — Engineering instructions

Google Drive is the authoritative production record: https://drive.google.com/drive/folders/1q0WdU_Aw2ouFfi6H8IgTUFiYVLAsVQzF
Read latest START_HERE, MASTER_STATE and checkpoint before production tasks. MASTER_STATE: https://drive.google.com/open?id=1AQhBsuO47dOJZnV_t7Ro7aGKt5ztyikJ
Never change locked canon without director approval. If Drive access is unavailable, report blocker; do not infer missing canon.
Phase 06: validate ENV-001 before dependent CGI tests. Verify Blender executable, bpy, Cycles CPU render, save/reopen and actual output; report GPU separately. Never fabricate test success. Preserve failed evidence. Use GitHub for scripts, configs and tests; Drive for assets, renders and dated checkpoints. Verify readback. No paid external generation without approval. Blender-first Cycles; test baseline 1920x1080, 24fps, 16:9. Keep changes reproducible and avoid committing secrets or large binary assets.
