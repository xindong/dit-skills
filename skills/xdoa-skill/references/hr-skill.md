# HR Skill

Use this reference for `xdoa hr`: attendance, leave balances and history, or leave workflows.

## Execution and authorization rules

- Queries are read-only and can be run directly when the user asks for them.
- `hr leave apply` and `hr leave create` change OA data. Do not run either command until the user has explicitly confirmed all of the following together: the exact leave type, the complete time range, and the reason (including an explicitly empty reason if the CLI permits it).
- `hr leave withdraw` also changes OA data. Do not run it until the user has explicitly confirmed the exact leave record ID.
- Immediately before applying, creating, or withdrawing leave, always show one complete human-readable summary of every parameter that will be sent and ask the user to confirm the whole summary.
- A general request, a confirmation of only some fields, or silence about an inferred/defaulted value does not count as authorization. Do not infer or silently fill any unconfirmed state-changing parameter.
- Do not add `--force` unless the user has clearly instructed an immediate submission or withdrawal without the CLI confirmation prompt.
- Prefer `--json` when values will be filtered, compared, or reused in a follow-up action.

## Authentication and environment

- Follow `references/cli-skill.md` for normal automatic authentication and recovery.
- HR uses the `home` authentication client, not an `hr` client. When an HR command requires login, run:

```bash
xdoa auth status home
xdoa auth login home
```

- Never use `xdoa auth login hr`.
- `xdoa hr` uses the default production environment. Use `--env test` only when the user explicitly requests the test environment.

## Read-only queries

### Attendance

```bash
# Current month
xdoa hr attendance

# Previous month
xdoa hr attendance --last-month

# Bypass the local cache and refresh it
xdoa hr attendance --refresh
```

### Leave balance and history

```bash
# Leave balance
xdoa hr leave

# Paginated history
xdoa hr leave history --page-size 20

# Filter history by leave-date range
xdoa hr leave history --start-date-min 2026-07-01 --start-date-max 2026-07-31
```

`history` accepts repeatable `--status` and `--type` filters. Use the `page_token` returned in a previous response as `--page-token` for the next page.

### Generic HR GET endpoint

```bash
xdoa hr get attendance
xdoa hr get leave
xdoa hr get leave-history --query "limit=20" --json
```

Supported aliases are `attendance`, `leave`, and `leave-history`; a concrete API path may also be supplied. Add `--refresh` to force a network request and refresh the local cache.

### Refresh identity cache

```bash
xdoa hr refresh-user
```

Use this only when HR data indicates that the gateway has stale identity information or the user specifically asks to refresh it.

## Leave workflows

### Create a leave request

Use the readable-time command when possible:

```bash
xdoa hr leave create \
  --type "法定年假" \
  --date "2026-07-28 上午 至 2026-07-29 下午" \
  --reason "个人事务"
```

Supported types are `法定年假`、`无限年假` and `事假`. For annual or unlimited leave, accepted examples include `2026-07-28 上午 至 2026-07-29 下午` and `2026-07-28 全天`. For personal leave, use times such as `2026-07-28 10:00 至 12:00`.

Use the explicit-field form only when a caller needs precise control:

```bash
xdoa hr leave apply \
  --leave-type "事假" \
  --start-date 2026-07-28 --start-time 10:00 \
  --end-date 2026-07-28 --end-time 12:00 \
  --reason "个人事务"
```

For day-based leave, specify `--start-half-day` and `--end-half-day` as `上午` or `下午` instead of times. After explicit authorization, submit normally; add `--force` only if the user requested it.

### Withdraw a leave request

First retrieve the history if the user has not supplied an unambiguous record ID. Then present the selected record and get confirmation before running:

```bash
xdoa hr leave withdraw <leave_record_id>
```

Only add `--force` with explicit authorization to bypass the CLI confirmation.
