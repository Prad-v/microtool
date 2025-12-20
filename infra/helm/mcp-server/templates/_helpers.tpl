{{- define "mcp-server.name" -}}
mcp-server
{{- end }}

{{- define "mcp-server.fullname" -}}
{{ .Release.Name }}-mcp-server
{{- end }}
