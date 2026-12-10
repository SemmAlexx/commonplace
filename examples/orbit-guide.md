# Orbit — Import and workspace guide

Synthetic product documentation. Orbit is fictional. Version 1.0.

## Importing records

Orbit accepts UTF-8 CSV imports with a maximum of 2,000 records per import.
The required column headers are title, owner and due_date.
Dates use the YYYY-MM-DD format. Duplicate rows are detected by the external_id
column when it is provided; the first occurrence is retained.
Failed validation produces a downloadable error list and creates no records.

## Workspace roles

Owners manage billing, members and workspace deletion.
Members create and update records but cannot manage billing.
Viewers can read records and export a CSV but cannot edit records or invite people.
Only owners can invite new workspace members.

## Exports

CSV exports include all records visible to the current role, up to 10,000 rows.
Archived records are excluded unless Include archived is selected.
Orbit does not have a WhatsApp integration in this synthetic product guide.
