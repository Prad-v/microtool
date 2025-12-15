{{- define "workflow-api.name" -}}
{{ include "workflow-api.fullname" . }}
{{- end }}

{{- define "workflow-api.fullname" -}}
{{ printf "%s-%s" .Release.Name "api" | trunc 63 | trimSuffix "-" }}
{{- end }}

