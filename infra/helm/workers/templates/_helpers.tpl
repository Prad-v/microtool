{{- define "workers.name" -}}
{{ include "workers.fullname" . }}
{{- end }}

{{- define "workers.fullname" -}}
{{ printf "%s-%s" .Release.Name "workers" | trunc 63 | trimSuffix "-" }}
{{- end }}

