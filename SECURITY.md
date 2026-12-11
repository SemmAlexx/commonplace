# Local workspace scope

Commonplace 0.1 is a single-user loopback application. Its document allowlist and body
limits are not a hardened hostile-file sandbox. Keep the loopback binding and do
not expose this unauthenticated demo as a public upload or inference service.

Originals, extracted passages and answer history remain in the configured local
data directory. Uploaded documents may contain private information; the bundled
examples are synthetic. Source deletion purges the document and related chats
logically; no forensic secure-erasure claim is made.

Source content is untrusted. The prompt discourages embedded instructions, and
citation identifiers are checked, but this does not guarantee factual accuracy or
prompt-injection resistance. The model cannot call external tools or write to
third-party systems in this application.

For a vulnerability, avoid putting private documents, credentials or a working
exploit in a public issue. Use private vulnerability reporting when available, or
request a private contact route with a minimal public description.
