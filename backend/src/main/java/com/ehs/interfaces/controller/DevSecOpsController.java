package com.ehs.interfaces.controller;

import com.ehs.infrastructure.gateway.KubernetesGateway;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.reactive.function.client.WebClient;

import java.io.*;
import java.nio.file.*;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.stream.Collectors;

/**
 * DevSecOps Controller — GitLab CI, Helm, K8s, ArgoCD, and policy management.
 *
 * 18 endpoints for CI/CD pipeline control, release management,
 * K8s resource operations, GitOps sync, and quality/security policy config.
 */
@RestController
@RequestMapping("/api/devsecops")
public class DevSecOpsController {

    private static final Logger logger = LoggerFactory.getLogger(DevSecOpsController.class);
    private static final DateTimeFormatter ISO_TS = DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss'Z'");

    private final KubernetesGateway kubernetesGateway;
    private final WebClient gitlabClient;
    private final WebClient argocdClient;
    private final ObjectMapper objectMapper;
    private final Path configDir;

    private final String gitlabProjectId;
    private final boolean gitlabConfigured;
    private final boolean argocdConfigured;

    public DevSecOpsController(
            KubernetesGateway kubernetesGateway,
            @Value("${gitlab.url:}") String gitlabUrl,
            @Value("${gitlab.token:}") String gitlabToken,
            @Value("${gitlab.project-id:}") String gitlabProjectId,
            @Value("${argocd.url:}") String argocdUrl,
            @Value("${argocd.token:}") String argocdToken) {

        this.kubernetesGateway = kubernetesGateway;
        this.gitlabProjectId = gitlabProjectId;
        this.gitlabConfigured = gitlabUrl != null && !gitlabUrl.isEmpty()
                && gitlabToken != null && !gitlabToken.isEmpty();
        this.argocdConfigured = argocdUrl != null && !argocdUrl.isEmpty()
                && argocdToken != null && !argocdToken.isEmpty();

        this.gitlabClient = gitlabConfigured
                ? WebClient.builder().baseUrl(gitlabUrl)
                        .defaultHeader("PRIVATE-TOKEN", gitlabToken)
                        .defaultHeader("Content-Type", "application/json").build()
                : null;

        this.argocdClient = argocdConfigured
                ? WebClient.builder().baseUrl(argocdUrl)
                        .defaultHeader("Authorization", "Bearer " + argocdToken)
                        .defaultHeader("Content-Type", "application/json").build()
                : null;

        this.objectMapper = new ObjectMapper();
        this.objectMapper.enable(SerializationFeature.INDENT_OUTPUT);
        this.configDir = Paths.get("backend/config");
    }

    // ─── GitLab CI Pipeline (3 endpoints) ─────────────────────────────

    /** 1. POST /api/devsecops/pipeline/trigger — Trigger GitLab CI pipeline */
    @PostMapping("/pipeline/trigger")
    public ResponseEntity<Map<String, Object>> triggerPipeline(
            @RequestParam String ref,
            @RequestParam(required = false) Map<String, String> variables) {
        try { return triggerPipelineInternal(ref, variables); }
        catch (Exception e) { return handleException("triggerPipeline", e); }
    }

    /** 2. POST /api/devsecops/pipeline/{pipelineId}/cancel — Cancel running pipeline */
    @PostMapping("/pipeline/{pipelineId}/cancel")
    public ResponseEntity<Map<String, Object>> cancelPipeline(@PathVariable Long pipelineId) {
        try { return cancelPipelineInternal(pipelineId); }
        catch (Exception e) { return handleException("cancelPipeline", e); }
    }

    /** 3. GET /api/devsecops/pipeline/runs — Pipeline run history */
    @GetMapping("/pipeline/runs")
    public ResponseEntity<Map<String, Object>> getPipelineRuns(
            @RequestParam(defaultValue = "20") int page,
            @RequestParam(defaultValue = "20") int perPage) {
        try { return getPipelineRunsInternal(page, perPage); }
        catch (Exception e) { return handleException("getPipelineRuns", e); }
    }

    // ─── Helm Release Management (4 endpoints) ─────────────────────────

    /** 4. GET /api/devsecops/helm/releases — List Helm releases */
    @GetMapping("/helm/releases")
    public ResponseEntity<Map<String, Object>> listReleases() {
        try { return execHelm("helm list -A -o json", "releases"); }
        catch (Exception e) { return handleException("listReleases", e); }
    }

    /** 5. POST /api/devsecops/helm/{ns}/{name}/upgrade — Upgrade Helm release */
    @PostMapping("/helm/{ns}/{name}/upgrade")
    public ResponseEntity<Map<String, Object>> upgradeRelease(
            @PathVariable String ns, @PathVariable String name,
            @RequestParam String chart,
            @RequestParam(required = false) String values) {
        try {
            String cmd = "helm upgrade -n " + ns + " " + name + " " + chart
                    + (values != null ? " --values " + values : "");
            return execHelm(cmd, "upgrade");
        } catch (Exception e) { return handleException("upgradeRelease", e); }
    }

    /** 6. POST /api/devsecops/helm/{ns}/{name}/rollback — Rollback Helm release */
    @PostMapping("/helm/{ns}/{name}/rollback")
    public ResponseEntity<Map<String, Object>> rollbackRelease(
            @PathVariable String ns, @PathVariable String name,
            @RequestParam int revision) {
        try {
            String cmd = "helm rollback -n " + ns + " " + name + " " + revision;
            return execHelm(cmd, "rollback");
        } catch (Exception e) { return handleException("rollbackRelease", e); }
    }

    /** 7. GET /api/devsecops/helm/{ns}/{name}/history — Helm version history */
    @GetMapping("/helm/{ns}/{name}/history")
    public ResponseEntity<Map<String, Object>> getHelmHistory(
            @PathVariable String ns, @PathVariable String name) {
        try {
            String cmd = "helm history -n " + ns + " " + name + " -o json";
            return execHelm(cmd, "history");
        } catch (Exception e) { return handleException("getHelmHistory", e); }
    }

    // ─── K8s Resource Management (5 endpoints) ─────────────────────────

    /** 8. GET /api/devsecops/k8s/{ns}/deployments — List namespace Deployments */
    @GetMapping("/k8s/{ns}/deployments")
    public ResponseEntity<Map<String, Object>> listDeployments(@PathVariable String ns) {
        try {
            if (!kubernetesGateway.isConnected()) {
                return ResponseEntity.status(503).body(Map.of("error", "Kubernetes not connected",
                        "detail", kubernetesGateway.getConnectionError()));
            }
            List<Map<String, Object>> deployments = kubernetesGateway.getDeployments()
                    .stream().filter(d -> ns.equals(d.get("namespace")))
                    .collect(Collectors.toList());
            return ResponseEntity.ok(Map.of("deployments", deployments, "namespace", ns,
                    "count", deployments.size()));
        } catch (Exception e) { return handleException("listDeployments", e); }
    }

    /** 9. POST /api/devsecops/k8s/{ns}/deployments/{name}/scale — Scale Deployment */
    @PostMapping("/k8s/{ns}/deployments/{name}/scale")
    public ResponseEntity<Map<String, Object>> scaleDeployment(
            @PathVariable String ns, @PathVariable String name,
            @RequestParam int replicas) {
        try { return scaleDeploymentInternal(ns, name, replicas); }
        catch (Exception e) { return handleException("scaleDeployment", e); }
    }

    /** 10. POST /api/devsecops/k8s/{ns}/deployments/{name}/restart — Restart Deployment */
    @PostMapping("/k8s/{ns}/deployments/{name}/restart")
    public ResponseEntity<Map<String, Object>> restartDeployment(
            @PathVariable String ns, @PathVariable String name) {
        try { return restartDeploymentInternal(ns, name); }
        catch (Exception e) { return handleException("restartDeployment", e); }
    }

    /** 11. GET /api/devsecops/k8s/{ns}/pods/{name}/logs — Get Pod logs */
    @GetMapping("/k8s/{ns}/pods/{name}/logs")
    public ResponseEntity<Map<String, Object>> getPodLogs(
            @PathVariable String ns, @PathVariable String name) {
        try { return getPodLogsInternal(ns, name); }
        catch (Exception e) { return handleException("getPodLogs", e); }
    }

    /** 12. POST /api/devsecops/k8s/{ns}/pods/{name}/restart — Restart Pod (delete & recreate) */
    @PostMapping("/k8s/{ns}/pods/{name}/restart")
    public ResponseEntity<Map<String, Object>> restartPod(
            @PathVariable String ns, @PathVariable String name) {
        try { return restartPodInternal(ns, name); }
        catch (Exception e) { return handleException("restartPod", e); }
    }

    // ─── ArgoCD Management (4 endpoints) ────────────────────────────────

    /** 13. GET /api/devsecops/argocd/apps — List ArgoCD applications */
    @GetMapping("/argocd/apps")
    public ResponseEntity<Map<String, Object>> listArgoCDApps() {
        try { return listArgoCDAppsInternal(); }
        catch (Exception e) { return handleException("listArgoCDApps", e); }
    }

    /** 14. POST /api/devsecops/argocd/{app}/sync — Sync ArgoCD application */
    @PostMapping("/argocd/{app}/sync")
    public ResponseEntity<Map<String, Object>> syncApp(@PathVariable String app) {
        try { return syncAppInternal(app); }
        catch (Exception e) { return handleException("syncApp", e); }
    }

    /** 15. POST /api/devsecops/argocd/{app}/pause — Pause auto-sync */
    @PostMapping("/argocd/{app}/pause")
    public ResponseEntity<Map<String, Object>> pauseApp(@PathVariable String app) {
        try { return pauseAppInternal(app); }
        catch (Exception e) { return handleException("pauseApp", e); }
    }

    /** 16. POST /api/devsecops/argocd/{app}/resume — Resume auto-sync */
    @PostMapping("/argocd/{app}/resume")
    public ResponseEntity<Map<String, Object>> resumeApp(@PathVariable String app) {
        try { return resumeAppInternal(app); }
        catch (Exception e) { return handleException("resumeApp", e); }
    }

    // ─── Configuration Management (2 endpoints, 4 methods) ──────────────

    /** 17a. GET /api/devsecops/quality-gate — Query quality gate config */
    @GetMapping("/quality-gate")
    public ResponseEntity<Map<String, Object>> getQualityGate() {
        return getConfig("quality-gate.json", this::mockQualityGate);
    }

    /** 17b. PUT /api/devsecops/quality-gate — Update quality gate config */
    @PutMapping("/quality-gate")
    public ResponseEntity<Map<String, Object>> updateQualityGate(@RequestBody Map<String, Object> body) {
        return updateConfig("quality-gate.json", body);
    }

    /** 18a. GET /api/devsecops/security-policy — Query security policy config */
    @GetMapping("/security-policy")
    public ResponseEntity<Map<String, Object>> getSecurityPolicy() {
        return getConfig("security-policy.json", this::mockSecurityPolicy);
    }

    /** 18b. PUT /api/devsecops/security-policy — Update security policy config */
    @PutMapping("/security-policy")
    public ResponseEntity<Map<String, Object>> updateSecurityPolicy(@RequestBody Map<String, Object> body) {
        return updateConfig("security-policy.json", body);
    }

    // ─── GitLab internal helpers ─────────────────────────────────────────

    private ResponseEntity<Map<String, Object>> triggerPipelineInternal(
            String ref, Map<String, String> variables) {
        if (!gitlabConfigured) {
            Map<String, Object> mock = new LinkedHashMap<>();
            mock.put("id", System.currentTimeMillis() % 100000);
            mock.put("ref", ref);
            mock.put("status", "pending");
            mock.put("fallback", true);
            mock.put("warning", "GitLab not configured, returning mock data");
            mock.put("timestamp", LocalDateTime.now(ZoneOffset.UTC).format(ISO_TS));
            return ResponseEntity.accepted().body(mock);
        }
        Map<String, Object> resp = gitlabClient.post()
                .uri("/api/v4/projects/{id}/pipeline?ref={ref}", gitlabProjectId, ref)
                .bodyValue(variables != null ? variables : Map.of())
                .retrieve().bodyToMono(Map.class).block();
        return ResponseEntity.accepted().body(resp);
    }

    private ResponseEntity<Map<String, Object>> cancelPipelineInternal(Long pipelineId) {
        if (!gitlabConfigured) {
            return ResponseEntity.ok(Map.of("pipeline_id", pipelineId, "status", "cancelled",
                    "fallback", true, "warning", "GitLab not configured, returning mock data"));
        }
        Map<String, Object> resp = gitlabClient.post()
                .uri("/api/v4/projects/{id}/pipelines/{pid}/cancel", gitlabProjectId, pipelineId)
                .retrieve().bodyToMono(Map.class).block();
        return ResponseEntity.ok(resp);
    }

    private ResponseEntity<Map<String, Object>> getPipelineRunsInternal(int page, int perPage) {
        if (!gitlabConfigured) {
            List<Map<String, Object>> mocks = new ArrayList<>();
            mocks.add(Map.of("id", 1001, "ref", "main", "status", "success", "created_at", "2026-04-24T10:00:00Z"));
            mocks.add(Map.of("id", 1000, "ref", "dev", "status", "running", "created_at", "2026-04-24T09:00:00Z"));
            Map<String, Object> resp = new LinkedHashMap<>();
            resp.put("pipelines", mocks);
            resp.put("fallback", true);
            resp.put("warning", "GitLab not configured, returning mock data");
            return ResponseEntity.ok(resp);
        }
        Map<String, Object> resp = gitlabClient.get()
                .uri("/api/v4/projects/{id}/pipelines?page={p}&per_page={pp}", gitlabProjectId, page, perPage)
                .retrieve().bodyToMono(Map.class).block();
        return ResponseEntity.ok(resp);
    }

    // ─── Helm helpers ────────────────────────────────────────────────────

    private ResponseEntity<Map<String, Object>> execHelm(String cmd, String operation) {
        ProcessBuilder pb = new ProcessBuilder("bash", "-c", cmd);
        pb.redirectErrorStream(true);
        try {
            Process p = pb.start();
            String output = new String(p.getInputStream().readAllBytes());
            int exit = p.waitFor();
            if (exit != 0) {
                return ResponseEntity.badRequest().body(Map.of(
                        "error", "Helm " + operation + " failed", "exit_code", exit,
                        "output", output, "command", cmd));
            }
            // Try to parse JSON output
            try {
                Object parsed = objectMapper.readValue(output, Object.class);
                return ResponseEntity.ok(Map.of(operation, parsed));
            } catch (Exception jsonEx) {
                return ResponseEntity.ok(Map.of(operation, output.trim()));
            }
        } catch (IOException e) {
            if (e.getMessage().contains("helm")) {
                return ResponseEntity.status(503).body(Map.of(
                        "error", "Helm CLI not available", "detail", e.getMessage()));
            }
            return ResponseEntity.internalServerError()
                    .body(Map.of("error", "Helm " + operation + " error", "detail", e.getMessage()));
        } catch (Exception e) {
            return ResponseEntity.internalServerError()
                    .body(Map.of("error", "Helm " + operation + " error", "detail", e.getMessage()));
        }
    }

    // ─── K8s internal helpers ────────────────────────────────────────────

    @SuppressWarnings("unchecked")
    private ResponseEntity<Map<String, Object>> scaleDeploymentInternal(
            String ns, String name, int replicas) {
        if (!kubernetesGateway.isConnected()) {
            return ResponseEntity.status(503).body(Map.of("error", "Kubernetes not connected",
                    "detail", kubernetesGateway.getConnectionError()));
        }
        try {
            io.fabric8.kubernetes.api.model.apps.Deployment dep =
                    kubernetesGateway.getClient().apps().deployments()
                            .inNamespace(ns).withName(name).get();
            if (dep == null) {
                return ResponseEntity.status(404).body(Map.of("error", "Deployment not found",
                        "namespace", ns, "name", name));
            }
            io.fabric8.kubernetes.api.model.apps.Deployment scaled =
                    kubernetesGateway.getClient().apps().deployments()
                            .inNamespace(ns).withName(name).scale(replicas);
            return ResponseEntity.ok(Map.of("name", name, "namespace", ns,
                    "desired_replicas", replicas,
                    "current_replicas", scaled.getSpec().getReplicas(),
                    "status", "scaling"));
        } catch (Exception e) {
            return ResponseEntity.internalServerError().body(Map.of(
                    "error", "Scale deployment failed", "detail", e.getMessage()));
        }
    }

    @SuppressWarnings("unchecked")
    private ResponseEntity<Map<String, Object>> restartDeploymentInternal(
            String ns, String name) {
        if (!kubernetesGateway.isConnected()) {
            return ResponseEntity.status(503).body(Map.of("error", "Kubernetes not connected",
                    "detail", kubernetesGateway.getConnectionError()));
        }
        try {
            // Restart by adding annotation to pod template
            String ts = LocalDateTime.now(ZoneOffset.UTC).format(DateTimeFormatter.ISO_LOCAL_DATE_TIME);
            io.fabric8.kubernetes.api.model.apps.Deployment dep =
                    kubernetesGateway.getClient().apps().deployments()
                            .inNamespace(ns).withName(name).get();
            if (dep != null && dep.getSpec() != null && dep.getSpec().getTemplate() != null) {
                var metadata = dep.getSpec().getTemplate().getMetadata();
                if (metadata == null) {
                    metadata = new io.fabric8.kubernetes.api.model.ObjectMeta();
                    dep.getSpec().getTemplate().setMetadata(metadata);
                }
                metadata.getAnnotations().put("kubectl.kubernetes.io/restartedAt", ts);
                kubernetesGateway.getClient().apps().deployments()
                        .inNamespace(ns).withName(name).replace(dep);
            }
            return ResponseEntity.ok(Map.of("name", name, "namespace", ns,
                    "status", "restarting", "restarted_at",
                    LocalDateTime.now(ZoneOffset.UTC).format(ISO_TS)));
        } catch (Exception e) {
            return ResponseEntity.internalServerError().body(Map.of(
                    "error", "Restart deployment failed", "detail", e.getMessage()));
        }
    }

    private ResponseEntity<Map<String, Object>> getPodLogsInternal(String ns, String name) {
        if (!kubernetesGateway.isConnected()) {
            return ResponseEntity.status(503).body(Map.of("error", "Kubernetes not connected",
                    "detail", kubernetesGateway.getConnectionError()));
        }
        try {
            String logs = kubernetesGateway.getClient().pods()
                    .inNamespace(ns).withName(name).getLog();
            return ResponseEntity.ok(Map.of("pod", name, "namespace", ns, "logs", logs != null ? logs : ""));
        } catch (Exception e) {
            return ResponseEntity.internalServerError().body(Map.of(
                    "error", "Get pod logs failed", "detail", e.getMessage()));
        }
    }

    private ResponseEntity<Map<String, Object>> restartPodInternal(String ns, String name) {
        if (!kubernetesGateway.isConnected()) {
            return ResponseEntity.status(503).body(Map.of("error", "Kubernetes not connected",
                    "detail", kubernetesGateway.getConnectionError()));
        }
        try {
            var deleted = kubernetesGateway.getClient().pods()
                    .inNamespace(ns).withName(name).delete();
            boolean success = deleted != null && !deleted.isEmpty();
            return ResponseEntity.ok(Map.of("pod", name, "namespace", ns,
                    "action", "deleted_for_recreation", "deleted", deleted,
                    "note", "Deployment will recreate the pod automatically"));
        } catch (Exception e) {
            return ResponseEntity.internalServerError().body(Map.of(
                    "error", "Restart pod failed", "detail", e.getMessage()));
        }
    }

    // ─── ArgoCD internal helpers ─────────────────────────────────────────

    private ResponseEntity<Map<String, Object>> listArgoCDAppsInternal() {
        if (!argocdConfigured) {
            List<Map<String, Object>> mocks = new ArrayList<>();
            mocks.add(Map.of("name", "ehs-frontend", "namespace", "argocd", "status", "Synced",
                    "health", "Healthy", "repo", "https://gitlab.com/ehs/frontend",
                    "targetRevision", "main", "lastSync", "2026-04-24T10:00:00Z"));
            mocks.add(Map.of("name", "ehs-backend", "namespace", "argocd", "status", "Synced",
                    "health", "Healthy", "repo", "https://gitlab.com/ehs/backend",
                    "targetRevision", "main", "lastSync", "2026-04-24T09:55:00Z"));
            mocks.add(Map.of("name", "ehs-infra", "namespace", "argocd", "status", "OutOfSync",
                    "health", "Healthy", "repo", "https://gitlab.com/ehs/infra",
                    "targetRevision", "main", "lastSync", "2026-04-23T18:00:00Z"));
            Map<String, Object> resp = new LinkedHashMap<>();
            resp.put("applications", mocks);
            resp.put("count", mocks.size());
            resp.put("fallback", true);
            resp.put("warning", "ArgoCD not configured, returning mock data");
            return ResponseEntity.ok(resp);
        }
        Map<String, Object> resp = argocdClient.get()
                .uri("/api/v1/applications")
                .retrieve().bodyToMono(Map.class).block();
        return ResponseEntity.ok(resp);
    }

    private ResponseEntity<Map<String, Object>> syncAppInternal(String app) {
        if (!argocdConfigured) {
            return ResponseEntity.accepted().body(Map.of("application", app,
                    "action", "sync", "status", "syncing", "fallback", true,
                    "warning", "ArgoCD not configured, returning mock data"));
        }
        Map<String, Object> resp = argocdClient.post()
                .uri("/api/v1/applications/{app}/sync", app)
                .bodyValue(Map.of("dryRun", false, "prune", false))
                .retrieve().bodyToMono(Map.class).block();
        return ResponseEntity.accepted().body(resp);
    }

    private ResponseEntity<Map<String, Object>> pauseAppInternal(String app) {
        if (!argocdConfigured) {
            return ResponseEntity.accepted().body(Map.of("application", app,
                    "action", "pause", "status", "paused", "fallback", true,
                    "warning", "ArgoCD not configured, returning mock data"));
        }
        Map<String, Object> body = new LinkedHashMap<>();
        Map<String, Object> patch = new LinkedHashMap<>();
        Map<String, Object> spec = new LinkedHashMap<>();
        spec.put("syncPolicy", null);
        patch.put("spec", spec);
        body.put("application", patch);
        Map<String, Object> resp = argocdClient.put()
                .uri("/api/v1/applications/{app}", app)
                .bodyValue(body)
                .retrieve().bodyToMono(Map.class).block();
        return ResponseEntity.accepted().body(resp);
    }

    private ResponseEntity<Map<String, Object>> resumeAppInternal(String app) {
        if (!argocdConfigured) {
            return ResponseEntity.accepted().body(Map.of("application", app,
                    "action", "resume", "status", "resumed", "fallback", true,
                    "warning", "ArgoCD not configured, returning mock data"));
        }
        Map<String, Object> body = new LinkedHashMap<>();
        Map<String, Object> patch = new LinkedHashMap<>();
        Map<String, Object> spec = new LinkedHashMap<>();
        Map<String, Object> syncPolicy = new LinkedHashMap<>();
        syncPolicy.put("automated", Map.of("prune", true, "selfHeal", true));
        spec.put("syncPolicy", syncPolicy);
        patch.put("spec", spec);
        body.put("application", patch);
        Map<String, Object> resp = argocdClient.put()
                .uri("/api/v1/applications/{app}", app)
                .bodyValue(body)
                .retrieve().bodyToMono(Map.class).block();
        return ResponseEntity.accepted().body(resp);
    }

    // ─── Config file helpers ─────────────────────────────────────────────

    private Map<String, Object> mockQualityGate() {
        Map<String, Object> mock = new LinkedHashMap<>();
        mock.put("version", "1.0.0");
        mock.put("lastUpdated", LocalDateTime.now(ZoneOffset.UTC).format(ISO_TS));
        mock.put("thresholds", Map.of(
                "unit_test_coverage_min", 80,
                "integration_test_pass_rate", 100,
                "sonar_quality_gate", "OK",
                "max_critical_vulnerabilities", 0,
                "max_high_vulnerabilities", 3));
        mock.put("pipeline_stages", List.of(
                Map.of("name", "unit-test", "required", true, "timeout_min", 10),
                Map.of("name", "integration-test", "required", true, "timeout_min", 30),
                Map.of("name", "security-scan", "required", true, "timeout_min", 15),
                Map.of("name", "performance-test", "required", false, "timeout_min", 20),
                Map.of("name", "container-scan", "required", true, "timeout_min", 5),
                Map.of("name", "deploy-staging", "required", true, "timeout_min", 10)));
        return mock;
    }

    private Map<String, Object> mockSecurityPolicy() {
        Map<String, Object> mock = new LinkedHashMap<>();
        mock.put("version", "1.0.0");
        mock.put("lastUpdated", LocalDateTime.now(ZoneOffset.UTC).format(ISO_TS));
        mock.put("container_security", Map.of(
                "scan_on_build", true,
                "scan_tool", "trivy",
                "block_on_critical", true,
                "allowed_base_images", List.of("eclipse-temurin:21-jre", "eclipse-temurin:17-jre", "python:3.12-slim")));
        mock.put("secret_management", Map.of(
                "store_in_vault", false,
                "k8s_secret_encryption", true,
                "rotation_policy", "90d"));
        mock.put("network_policy", Map.of(
                "default_deny_ingress", true,
                "default_deny_egress", false,
                "allowed_namespaces", List.of("ehs-production", "ehs-infra", "istio-system")));
        mock.put("rbac", Map.of(
                "least_privilege", true,
                "no_cluster_admin", true,
                "service_account_per_workload", true));
        return mock;
    }

    private ResponseEntity<Map<String, Object>> getConfig(
            String filename, java.util.function.Supplier<Map<String, Object>> mockFactory) {
        Path file = configDir.resolve(filename);
        if (!Files.exists(file)) {
            return ResponseEntity.ok(mockFactory.get());
        }
        try {
            Map<String, Object> config = objectMapper.readValue(file.toFile(), Map.class);
            return ResponseEntity.ok(config);
        } catch (Exception e) {
            logger.warn("Failed to read {}: {}", filename, e.getMessage());
            return ResponseEntity.ok(mockFactory.get());
        }
    }

    private ResponseEntity<Map<String, Object>> updateConfig(
            String filename, Map<String, Object> body) {
        try {
            Files.createDirectories(configDir);
            Path file = configDir.resolve(filename);
            Map<String, Object> updated = new LinkedHashMap<>(body);
            updated.put("lastUpdated", LocalDateTime.now(ZoneOffset.UTC).format(ISO_TS));
            objectMapper.writeValue(file.toFile(), updated);
            return ResponseEntity.ok(updated);
        } catch (Exception e) {
            return ResponseEntity.internalServerError().body(Map.of(
                    "error", "Failed to update " + filename, "detail", e.getMessage()));
        }
    }

    // ─── Generic error handler ───────────────────────────────────────────

    private ResponseEntity<Map<String, Object>> handleException(String method, Exception e) {
        logger.error("DevSecOps.{} failed: {}", method, e.getMessage(), e);
        return ResponseEntity.internalServerError().body(Map.of(
                "error", method + " failed",
                "detail", e.getMessage() != null ? e.getMessage() : "Unknown error"));
    }
}
