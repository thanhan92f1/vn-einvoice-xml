# Security policy

## Supported versions

Only the latest release receives security fixes.

## Reporting a vulnerability

Please report vulnerabilities privately through GitHub's
[private vulnerability reporting](https://github.com/thanhan92f1/vn-einvoice-xml/security/advisories/new)
("Report a vulnerability" on the Security tab). Do not open a public issue.

Invoices arrive from third parties, so the parser treats every file as
untrusted. XML entity expansion, external entities and DTD tricks are
rejected through defusedxml; crashes, hangs or memory exhaustion caused by
a crafted file are security issues.

Do not attach real invoices to reports; a synthetic file that reproduces
the problem is enough.
