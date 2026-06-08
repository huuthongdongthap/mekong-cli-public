# Autonomous Goal Engine

`cook-auto` creates, runs, checkpoints, and verifies a persisted goal.

```bash
mekong cook-auto "{{args}}" --profile smoke --auto
```

The JSON contract includes `status_command`, `resume_command`,
`verify_command`, `status_json_command`, `resume_json_command`, and
`verify_json_command`. The `--auto` flag is accepted for AGY and slash-command
compatibility.
