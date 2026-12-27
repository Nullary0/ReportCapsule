# Security

Use [GitHub private vulnerability reporting](https://github.com/Nullary0/ReportCapsule/security/advisories/new) for suspected vulnerabilities. If the form is unavailable, keep the details private and ask the maintainer to enable it. Never post real reports, screenshots, traces, authentication state or tokens in public issues.

Include the tool version, Python version, OS, expected behavior and a small synthetic reproducer.

## Scope

Run the trusted script with `-I` on a stationary local copy in a directory you control. Keep the tool outside the report. The scanner checks path components with filesystem metadata, rejects links and never extracts archive members onto disk. It assumes trusted ancestors of the selected root. It does not isolate a live writer swapping files between checks, mount points or network filesystems. Use an isolated environment with resource limits for untrusted inputs. Size checks alone cannot bound all parser costs.

An HTML report can contain executable code and sensitive text even when every referenced attachment exists. ReportCapsule reads embedded metadata, including inline bodies, in memory. It omits those bodies from its output. It does not detect or remove secrets. Review even the diagnostic before sharing. Never treat a successful result as permission to publish the original folder.
