{{/*
Expand the name of the chart.
*/}}
{{- define "ehs.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
*/}}
{{- define "ehs.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{- define "ehs.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "ehs.labels" -}}
helm.sh/chart: {{ include "ehs.chart" . }}
{{ include "ehs.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
app.kubernetes.io/part-of: ehs
{{- end }}

{{/*
Selector labels
*/}}
{{- define "ehs.selectorLabels" -}}
app.kubernetes.io/name: {{ include "ehs.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Component labels helper
Usage: include "ehs.componentLabels" (dict "component" "frontend" "context" $)
*/}}
{{- define "ehs.componentLabels" -}}
app: {{ .component }}
app.kubernetes.io/part-of: ehs
{{- end }}

{{/*
Service name helper — appends service name to release
Usage: include "ehs.serviceName" (dict "serviceName" "frontend" "context" $)
*/}}
{{- define "ehs.serviceName" -}}
{{ printf "%s-%s" .context.Release.Name .serviceName | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Image pull policy
*/}}
{{- define "ehs.imagePullPolicy" -}}
{{- .Values.global.imagePullPolicy | default "IfNotPresent" }}
{{- end }}

{{/*
Namespace
*/}}
{{- define "ehs.namespace" -}}
{{- .Values.global.namespace | default "ehs" }}
{{- end }}

{{/*
Storage class
*/}}
{{- define "ehs.storageClass" -}}
{{- .Values.global.storageClass | default "local-path" }}
{{- end }}
