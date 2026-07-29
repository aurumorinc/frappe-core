# Frappe Core Document Upsert Usage Guide

The [`frappe_core.doc.upsert`](../frappe_core/doc.py:4) API endpoint provides an atomic mechanism to create or update documents in Frappe based on filter criteria, featuring built-in MariaDB deadlock retry logic.

---

## Endpoint Details

- **Endpoint**: `/api/method/frappe_core.doc.upsert`
- **HTTP Method**: `POST`
- **Authentication**: Token (`Authorization: token <api_key>:<api_secret>`) or Session Cookie

---

## Parameters

| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `filters` | `List[List[str]]` or `str` | Yes | List of list filter conditions e.g. `[["DocType", "field", "=", "value"]]`. Can be passed in body or URL query parameter. |
| `**kwargs` | `Dict[str, Any]` | No | Additional field names and values to assign or update on the document. |

---

## Usage Examples (`curl`)

### 1. Create a New Document or Update Existing (`POST` JSON Body)

If no `ToDo` document exists matching `description = "Sync Lead Data"`, a new record is created with `status = "Open"` and `priority = "High"`. If a match is found, the existing document is updated.

```bash
curl -X POST "https://your-site.com/api/method/frappe_core.doc.upsert" \
  -H "Authorization: token api_key:api_secret" \
  -H "Content-Type: application/json" \
  -d '{
    "filters": [["ToDo", "description", "=", "Sync Lead Data"]],
    "status": "Open",
    "priority": "High"
  }'
```

### 2. Update Status of Existing Document (`POST` JSON Body)

```bash
curl -X POST "https://your-site.com/api/method/frappe_core.doc.upsert" \
  -H "Authorization: token api_key:api_secret" \
  -H "Content-Type: application/json" \
  -d '{
    "filters": [["ToDo", "description", "=", "Sync Lead Data"]],
    "status": "Closed"
  }'
```

### 3. Filters Passed via URL Query Parameter

When `filters` is passed in URL query arguments (URL-encoded string), additional fields can still be provided in the JSON body payload:

```bash
curl -X POST "https://your-site.com/api/method/frappe_core.doc.upsert?filters=%5B%5B%22ToDo%22%2C%22description%22%2C%22%3D%22%2C%22Sync%20Lead%20Data%22%5D%5D" \
  -H "Authorization: token api_key:api_secret" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "Closed",
    "priority": "Low"
  }'
```

---

## Response Format

### Success Response (`200 OK`)

```json
{
  "message": {
    "name": "7pdvbcjunv",
    "owner": "Administrator",
    "creation": "2026-07-29 15:42:06.123456",
    "modified": "2026-07-29 15:42:06.123456",
    "modified_by": "Administrator",
    "docstatus": 0,
    "idx": 0,
    "status": "Open",
    "priority": "High",
    "description": "Sync Lead Data",
    "doctype": "ToDo"
  }
}
```

### Invalid Filters Error (`417 Expectation Failed` / `ValidationError`)

```json
{
  "exception": "frappe.exceptions.ValidationError",
  "exc_type": "ValidationError",
  "_server_messages": "[\"{\\\"message\\\": \\\"Filters must be a list of lists, e.g. [['DocType', 'field', '=', 'value']]\\\"}\"]"
}
```
