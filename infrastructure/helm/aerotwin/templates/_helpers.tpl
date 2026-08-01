{{- define "aerotwin.labels" -}}
app.kubernetes.io/name: aerotwin
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
{{- end -}}

{{- define "aerotwin.component" -}}
{{- required "A valid .Values.component is required" .component -}}
{{- end -}}

{{- define "aerotwin.selectorLabels" -}}
app: {{ .selector }}
{{- end -}}
