{{- define "workflow-portal.name" -}}
{{ include "workflow-portal.fullname" . }}
{{- end }}

{{- define "workflow-portal.fullname" -}}
{{ printf "%s-%s" .Release.Name "portal" | trunc 63 | trimSuffix "-" }}
{{- end }}

