# ggez

ggez keeps a feature’s product requirements (PRD) and task plan in two files.

1. Fill the PRD, record its revision, and get approval.
2. Generate tasks from that revision, record them, and get approval.
3. Build and test. Each task records one fixed Result.
4. Check the PRD acceptance list when the outcome is ready.

## install

```sh
curl -fsSL https://raw.githubusercontent.com/varelycode/ggez/main/scripts/install.sh | sh
```

Requires macOS or Linux, Python 3.9+, and curl.

## use it

```sh
ggez init
ggez --version
ggez plan "my next feature"
ggez revise prd
ggez revise tasks
ggez check
ggez status
```

Use the [Codex skill](templates/ggez/SKILL.md) for `$ggez`, `$ggez plan`, `$ggez tasks`, and `$ggez build`. Add `--unverified` to build to skip per-task review while keeping checks.

`init` previews changes. `check` and `status` are read-only.

Update an installed CLI with `ggez update`.

See the [working agreement](docs/workflow.md) and [agent rules](AGENTS.md).
