# Frappe Core Document Upsert Usage Guide

The [`frappe_core.doc.upsert`](../frappe_core/doc.py:4) API endpoint provides an atomic mechanism to create or update documents in Frappe based on filter criteria passed via URL query parameters, featuring built-in MariaDB deadlock retry logic.

---

## Endpoint Details

- **Endpoint**: `/api/method/frappe_core.doc.upsert`
- **HTTP Method**: `POST`
- **Authentication**: Token (`Authorization: token <api_key>:<api_secret>`) or Session Cookie

---

## Parameters

| Parameter | Type | Location | Description |
| :--- | :--- | :--- | :--- |
| `filters` | `List[List[str]]` or `str` | URL Query Parameter | Filter conditions passed as URL-encoded JSON string, e.g. `filters=[["DocType", "field", "=", "value"]]`. |
| `**kwargs` | `Dict[str, Any]` | Body Data | Key-value pairs of document fields to assign or update. |

---

## Usage Examples (`curl`)

In all examples, `filters` is passed strictly in the **URL query parameter** (URL-encoded JSON list of lists), while payload field attributes are provided in the POST JSON body payload (`-d`).

### 1. Upserting a `ToDo` Record

Passes `filters` in query parameter `filters=[["ToDo","description","=","Sync Lead Data"]]`:

```bash
curl -X POST "https://your-site.com/api/method/frappe_core.doc.upsert?filters=%5B%5B%22ToDo%22%2C%22description%22%2C%22%3D%22%2C%22Sync%20Lead%20Data%22%5D%5D" \
  -H "Authorization: token api_key:api_secret" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "Open",
    "priority": "High"
  }'
```

### 2. Upserting a `History` Record

Passes `filters` in query parameter `filters=[["History","url","=","https://example.com/page-1"],["History","reference_name","=","CRM-LEAD-2026-0001"]]`:

```bash
curl -X POST "https://your-site.com/api/method/frappe_core.doc.upsert?filters=%5B%5B%22History%22%2C%22url%22%2C%22%3D%22%2C%22https%3A%2F%2Fexample.com%2Fpage-1%22%5D%2C%5B%22History%22%2C%22reference_name%22%2C%22%3D%22%2C%22CRM-LEAD-2026-0001%22%5D%5D" \
  -H "Authorization: token api_key:api_secret" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/page-1",
    "reference_doctype": "CRM Lead",
    "reference_name": "CRM-LEAD-2026-0001",
    "markdown": "# Page Visit Summary\nVisited contact page and viewed pricing.",
    "html": "<h1>Page Visit Summary</h1><p>Visited contact page and viewed pricing.</p>"
  }'
```

### 3. Upserting a `History Group` Record

Passes `filters` in query parameter `filters=[["History Group","url","=","https://example.com/pricing"],["History Group","reference_name","=","CRM-LEAD-2026-0001"]]`:

```bash
curl -X POST "https://your-site.com/api/method/frappe_core.doc.upsert?filters=%5B%5B%22History%20Group%22%2C%22url%22%2C%22%3D%22%2C%22https%3A%2F%2Fexample.com%2Fpricing%22%5D%2C%5B%22History%20Group%22%2C%22reference_name%22%2C%22%3D%22%2C%22CRM-LEAD-2026-0001%22%5D%5D" \
  -H "Authorization: token api_key:api_secret" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/pricing",
    "reference_doctype": "CRM Lead",
    "reference_name": "CRM-LEAD-2026-0001",
    "history": [
      {
        "history": "HIST-2026-00001"
      }
    ]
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
