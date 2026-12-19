# R22.002 — source inventory (2026-12-19)

Read-only Windows preflight on the research host, under the remote agent identity. No event contents, host identifiers, local model paths or secrets published.

| Source | Result |
|---|---|
| System | enabled, one record readable |
| Application | enabled, one record readable |
| Security | enabled, one record readable |
| PowerShell Operational | enabled, one record readable |
| CodeIntegrity Operational | enabled, one record readable |
| Defender Operational | enabled, one record readable |
| Sysmon Operational | channel not found |
| Bielik local API | model listing returned bielik-research-q8 |
| GPT-OSS local API | model listing returned gpt-oss-20b-MXFP4.gguf |

Get-FileHash, Get-CimInstance and Get-WinEvent available. No audit policy, permission, monitor or model changes. API listing is not inference verification. Security readability under the agent does not establish access under the interactive operator or monitor identity. A readable event is not evidence of full coverage, independent causality or consumption. Sysmon absence does not prove absence of all equivalent telemetry.

Next: isolated file-effect witness using separate process and private temporary directory; bind object identity, content and observation time, record missing observations explicitly. Test identical effects under alternative causes. Keep consumption witness separate; do not certify LIVE from file observation alone.
