# Changelog

## 0.2.0

- Added standard effect annotations and parameter descriptions to all 15 tools.
- Marked `cell_phone` and `email` as required on the three create tools, matching existing validation. Reads and updates still use a LeadID.
- Renamed the intake prompt inputs `contact_name` and `phone` to `full_name` and `cell_phone`. Added optional `lead_provider` and a call wrap-up prompt.
- Added capabilities, workflow and safety references. Existing resource URIs remain available. The lead field guide now uses `required_for_create`.
- Added error codes and recovery steps to tool failures, including reserved custom fields.
- Added client setup examples and documented the opt-in Streamable HTTP transport.
