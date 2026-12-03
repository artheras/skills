# Runtime capabilities

The workflow is portable; tool names and permissions are runtime-specific.
Check the actual tool inventory and the host's authorization before execution.

| Capability | Current Aria Code implementation | Other connected hosts |
|---|---|---|
| File/frame tree | `aria.figma.read_file(file_key, depth)` | Discover the connector's design reader |
| Comments | `aria.figma.comments(file_key)` | Optional connector comment reader |
| Deep node inspection | Limited to data returned by the file reader | Requires a node/design-context capability |
| Asset export | No dedicated tool in the inspected Go runtime | Requires a connected export capability |
| Variable/mode export | No dedicated tool in the inspected Go runtime | Requires actual variable data or a user export |

For a host with different tools, its adapter must map the needed capabilities
and update the effective allowlist before activation. A mapping is valid only
when the tool exists in the current session. Installing this directory does not
install a Figma connector, grant access to a file, or implement missing endpoints.

An unavailable export or variable API yields a partial translation with named
gaps. Do not reconstruct brand logos or invent token values to fill those gaps.
