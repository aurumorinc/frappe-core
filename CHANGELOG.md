# Changelog v16.1.0

## Breaking Changes

* **WebP Image Conversion**: Added automatic image-to-webp conversion on upload/validate, requiring Pillow dependency and background job processing.
  * **Severity**: High
  * **Migration**: Ensure Pillow is installed in your python environment and run background worker processes to handle queued image migrations.
* **Upsert Method**: Implemented new whitelisted upsert endpoint with deadlock retry logic and filter parsing.
  * **Severity**: Medium
  * **Migration**: Update client integrations to utilize the new upsert endpoint where applicable.
* **Model Provider Doctype**: Introduced new doctypes to manage AI models and providers with preseeded installation hooks.
  * **Severity**: Medium
  * **Migration**: Run database migrations to install the new AI Model and Model Provider doctypes.

## New Features

* **WebP Conversion**: Added automatic image-to-webp conversion on upload/validate, background job enqueueing for migrations, post-model-sync patch for existing images, and Pillow dependency. (Commits: [7d1a868](https://github.com/aurumorinc/frappe-core/commit/7d1a8685), [6c30200](https://github.com/aurumorinc/frappe-core/commit/6c30200a), [d8fed0b](https://github.com/aurumorinc/frappe-core/commit/d8fed0bc))
* **File Access Control**: Implemented secure time-limited presigned URLs using JWT, custom JS and permission handlers for File doctype, relative path assertions, and public file dashboard updates. (Commits: [4baedbf](https://github.com/aurumorinc/frappe-core/commit/4baedbf3), [82de927](https://github.com/aurumorinc/frappe-core/commit/82de927b), [1905f0f](https://github.com/aurumorinc/frappe-core/commit/1905f0f2))
* **Upsert Endpoint**: Implemented new whitelisted upsert endpoint with deadlock retry logic, filter parsing, and comprehensive unit/integration tests. (Commits: [956c393](https://github.com/aurumorinc/frappe-core/commit/956c3934), [e2476e1](https://github.com/aurumorinc/frappe-core/commit/e2476e12))
* **AI Model Doctype**: Introduced new doctypes to manage AI models and providers, with preseeded installation hooks and tests. (Commit: [7d0420d](https://github.com/aurumorinc/frappe-core/commit/7d0420df))

## Improvements

* **Whitelist Configuration**: Removed override_whitelisted_methods configuration mapping CRM upsert API to frappe_core. (Commit: [ec33905](https://github.com/aurumorinc/frappe-core/commit/ec339051))
* **PyJWT Dependency**: Added PyJWT to project dependencies for token handling. (Commit: [06b5e8e](https://github.com/aurumorinc/frappe-core/commit/06b5e8e1))

## Infrastructure

* **Release Workflow**: Added GitHub Actions release workflow and bumped project version from 0.0.1 to 16.0.0 with bumpver configuration. (Commits: [7e33338](https://github.com/aurumorinc/frappe-core/commit/7e333383), [d9453fa](https://github.com/aurumorinc/frappe-core/commit/d9453fa0))
* **Project Initialization**: Initialized base Frappe app directory, project boilerplate, pre-commit hooks, and initial version 0.0.1. (Commit: [cfa7a0f](https://github.com/aurumorinc/frappe-core/commit/cfa7a0f3))
