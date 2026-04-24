package com.ehs.infrastructure.gateway;

import io.fabric8.kubernetes.api.model.*;
import io.fabric8.kubernetes.client.KubernetesClient;
import io.fabric8.kubernetes.client.KubernetesClientBuilder;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import java.time.Instant;
import java.time.format.DateTimeFormatter;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;

/**
 * Kubernetes Gateway — 连接真实 K8s 集群，提供基础设施数据
 *
 * 使用 Fabric8 Kubernetes Client 6.x，自动从 ~/.kube/config 或 KUBECONFIG 环境变量读取配置。
 * 连接失败时优雅降级，返回错误状态而非抛出异常。
 */
@Component
public class KubernetesGateway {

    private static final Logger logger = LoggerFactory.getLogger(KubernetesGateway.class);

    private KubernetesClient client;
    private volatile boolean connected = false;
    private String connectionError = null;

    @PostConstruct
    public void init() {
        try {
            logger.info("Initializing Kubernetes client...");
            this.client = new KubernetesClientBuilder().build();
            // Quick connectivity check
            String version = client.getKubernetesVersion().getGitVersion();
            this.connected = true;
            logger.info("Connected to Kubernetes cluster: {}", version);
        } catch (Exception e) {
            this.connected = false;
            this.connectionError = e.getMessage();
            logger.error("Failed to connect to Kubernetes cluster: {}", e.getMessage(), e);
        }
    }

    @PreDestroy
    public void destroy() {
        if (client != null) {
            client.close();
        }
    }

    public KubernetesClient getClient() {
        return client;
    }

    public boolean isConnected() {
        return connected;
    }

    public String getConnectionError() {
        return connectionError;
    }

    // ─── Nodes ────────────────────────────────────────────────────

    public List<Map<String, Object>> getNodes() {
        if (!connected) return List.of();
        try {
            return client.nodes().list().getItems().stream()
                    .map(this::nodeToMap)
                    .collect(Collectors.toList());
        } catch (Exception e) {
            logger.warn("Failed to list nodes: {}", e.getMessage());
            return List.of();
        }
    }

    private Map<String, Object> nodeToMap(Node node) {
        String status = "Unknown";
        for (NodeCondition cond : node.getStatus().getConditions()) {
            if ("Ready".equals(cond.getType())) {
                status = "True".equals(cond.getStatus()) ? "Ready" : "NotReady";
                break;
            }
        }

        // Extract roles from labels
        String roles = "worker";
        Map<String, String> labels = node.getMetadata().getLabels();
        if (labels != null) {
            if (labels.containsKey("node-role.kubernetes.io/control-plane")) {
                roles = "control-plane";
            } else if (labels.containsKey("node-role.kubernetes.io/master")) {
                roles = "master";
            }
        }

        // CPU and memory capacity
        String cpu = "unknown";
        String memory = "unknown";
        Map<String, Quantity> capacity = node.getStatus().getAllocatable();
        if (capacity != null) {
            Quantity cpuQ = capacity.get("cpu");
            Quantity memQ = capacity.get("memory");
            if (cpuQ != null) cpu = cpuQ.getAmount();
            if (memQ != null) memory = memQ.getAmount();
        }

        return Map.of(
                "name", node.getMetadata().getName(),
                "status", status,
                "roles", roles,
                "cpu", cpu,
                "memory", memory,
                "osImage", nullToEmpty(node.getStatus().getNodeInfo().getOsImage()),
                "kernelVersion", nullToEmpty(node.getStatus().getNodeInfo().getKernelVersion()),
                "kubernetesVersion", nullToEmpty(node.getStatus().getNodeInfo().getKubeletVersion()),
                "internalIp", getInternalIp(node),
                "age", formatAge(node.getMetadata().getCreationTimestamp())
        );
    }

    // ─── Pods ─────────────────────────────────────────────────────

    public List<Map<String, Object>> getPods() {
        if (!connected) return List.of();
        try {
            return client.pods().inAnyNamespace().list().getItems().stream()
                    .map(this::podToMap)
                    .collect(Collectors.toList());
        } catch (Exception e) {
            logger.warn("Failed to list pods: {}", e.getMessage());
            return List.of();
        }
    }

    private Map<String, Object> podToMap(Pod pod) {
        String status = "Unknown";
        int restarts = 0;
        String age = formatAge(pod.getMetadata().getCreationTimestamp());

        PodStatus ps = pod.getStatus();
        if (ps != null) {
            status = nullToEmpty(ps.getPhase());
            List<ContainerStatus> containerStatuses = ps.getContainerStatuses();
            if (containerStatuses != null && !containerStatuses.isEmpty()) {
                restarts = containerStatuses.stream().mapToInt(ContainerStatus::getRestartCount).sum();
                // Use first container's ready status for more detail
                for (ContainerStatus cs : containerStatuses) {
                    if (cs.getState() != null && cs.getState().getWaiting() != null) {
                        status = cs.getState().getWaiting().getReason();
                        break;
                    }
                    if (cs.getState() != null && cs.getState().getTerminated() != null) {
                        status = cs.getState().getTerminated().getReason();
                        break;
                    }
                }
            }
        }

        // CPU/memory requests (not actual usage — requires metrics-server for that)
        String cpu = "n/a";
        String memory = "n/a";
        PodSpec spec = pod.getSpec();
        if (spec != null && spec.getContainers() != null && !spec.getContainers().isEmpty()) {
            ResourceRequirements resources = spec.getContainers().get(0).getResources();
            if (resources != null && resources.getRequests() != null) {
                Quantity cpuQ = resources.getRequests().get("cpu");
                Quantity memQ = resources.getRequests().get("memory");
                if (cpuQ != null) cpu = cpuQ.getAmount();
                if (memQ != null) memory = memQ.getAmount();
            }
        }

        return Map.of(
                "name", pod.getMetadata().getName(),
                "namespace", pod.getMetadata().getNamespace(),
                "status", status,
                "restarts", restarts,
                "cpu", cpu,
                "memory", memory,
                "age", age,
                "node", nullToEmpty(pod.getSpec() != null ? pod.getSpec().getNodeName() : null),
                "ip", nullToEmpty(ps != null ? ps.getPodIP() : null)
        );
    }

    // ─── Deployments ──────────────────────────────────────────────

    public List<Map<String, Object>> getDeployments() {
        if (!connected) return List.of();
        try {
            return client.apps().deployments().inAnyNamespace().list().getItems().stream()
                    .map(this::deploymentToMap)
                    .collect(Collectors.toList());
        } catch (Exception e) {
            logger.warn("Failed to list deployments: {}", e.getMessage());
            return List.of();
        }
    }

    private Map<String, Object> deploymentToMap(io.fabric8.kubernetes.api.model.apps.Deployment dep) {
        io.fabric8.kubernetes.api.model.apps.DeploymentSpec spec = dep.getSpec();
        io.fabric8.kubernetes.api.model.apps.DeploymentStatus status = dep.getStatus();

        int replicas = spec != null && spec.getReplicas() != null ? spec.getReplicas() : 0;
        int ready = status != null && status.getReadyReplicas() != null ? status.getReadyReplicas() : 0;
        int updated = status != null && status.getUpdatedReplicas() != null ? status.getUpdatedReplicas() : 0;
        int available = status != null && status.getAvailableReplicas() != null ? status.getAvailableReplicas() : 0;

        String deployStatus = (ready == replicas) ? "Ready" : "NotReady";

        return Map.of(
                "name", dep.getMetadata().getName(),
                "namespace", dep.getMetadata().getNamespace(),
                "replicas", replicas + "/" + replicas,
                "ready", ready + "/" + replicas,
                "updated", updated,
                "available", available,
                "status", deployStatus,
                "age", formatAge(dep.getMetadata().getCreationTimestamp()),
                "strategy", spec != null && spec.getStrategy() != null ? spec.getStrategy().getType() : "RollingUpdate"
        );
    }

    // ─── Services ─────────────────────────────────────────────────

    public List<Map<String, Object>> getServices() {
        if (!connected) return List.of();
        try {
            return client.services().inAnyNamespace().list().getItems().stream()
                    .map(this::serviceToMap)
                    .collect(Collectors.toList());
        } catch (Exception e) {
            logger.warn("Failed to list services: {}", e.getMessage());
            return List.of();
        }
    }

    private Map<String, Object> serviceToMap(io.fabric8.kubernetes.api.model.Service svc) {
        String type = nullToEmpty(svc.getSpec() != null ? svc.getSpec().getType() : "ClusterIP");
        String clusterIP = nullToEmpty(svc.getSpec() != null ? svc.getSpec().getClusterIP() : "None");
        List<String> externalIPs = svc.getSpec() != null && svc.getSpec().getExternalIPs() != null
                ? svc.getSpec().getExternalIPs() : List.of();

        String ports = "n/a";
        if (svc.getSpec() != null && svc.getSpec().getPorts() != null) {
            ports = svc.getSpec().getPorts().stream()
                    .map(p -> p.getPort() + "/" + nullToEmpty(p.getProtocol()) +
                            (p.getTargetPort() != null && p.getTargetPort().getIntVal() != p.getPort()
                                    ? "->" + p.getTargetPort().getIntVal() : ""))
                    .collect(Collectors.joining(", "));
        }

        return Map.of(
                "name", svc.getMetadata().getName(),
                "namespace", svc.getMetadata().getNamespace(),
                "type", type,
                "clusterIP", clusterIP,
                "externalIPs", externalIPs.isEmpty() ? "<none>" : String.join(", ", externalIPs),
                "ports", ports,
                "age", formatAge(svc.getMetadata().getCreationTimestamp())
        );
    }

    // ─── Namespaces ───────────────────────────────────────────────

    public List<Map<String, Object>> getNamespaces() {
        if (!connected) return List.of();
        try {
            return client.namespaces().list().getItems().stream()
                    .map(this::namespaceToMap)
                    .collect(Collectors.toList());
        } catch (Exception e) {
            logger.warn("Failed to list namespaces: {}", e.getMessage());
            return List.of();
        }
    }

    private Map<String, Object> namespaceToMap(Namespace ns) {
        String phase = ns.getStatus() != null ? nullToEmpty(ns.getStatus().getPhase()) : "Unknown";
        return Map.of(
                "name", ns.getMetadata().getName(),
                "status", phase,
                "age", formatAge(ns.getMetadata().getCreationTimestamp())
        );
    }

    // ─── Aggregated K8s Status (for /api/infra/k8s endpoint) ──────

    public Map<String, Object> getK8sStatus() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("connected", connected);
        result.put("timestamp", DateTimeFormatter.ISO_INSTANT.format(Instant.now()));

        if (!connected) {
            result.put("error", connectionError != null ? connectionError : "Unknown error");
            result.put("nodes", List.of());
            result.put("pods", List.of());
            result.put("deployments", List.of());
            result.put("services", List.of());
            result.put("namespaces", List.of());
            return result;
        }

        result.put("nodes", getNodes());
        result.put("pods", getPods());
        result.put("deployments", getDeployments());
        result.put("services", getServices());
        result.put("namespaces", getNamespaces());
        return result;
    }

    // ─── Helpers ──────────────────────────────────────────────────

    private String nullToEmpty(String s) {
        return s != null ? s : "n/a";
    }

    private String getInternalIp(Node node) {
        if (node.getStatus() == null || node.getStatus().getAddresses() == null) return "n/a";
        return node.getStatus().getAddresses().stream()
                .filter(a -> "InternalIP".equals(a.getType()))
                .map(io.fabric8.kubernetes.api.model.NodeAddress::getAddress)
                .findFirst()
                .orElse("n/a");
    }

    private String formatAge(String timestamp) {
        if (timestamp == null) return "n/a";
        try {
            Instant created = Instant.parse(timestamp);
            long days = TimeUnit.MILLISECONDS.toDays(System.currentTimeMillis() - created.toEpochMilli());
            if (days > 0) return days + "d";
            long hours = TimeUnit.MILLISECONDS.toHours(System.currentTimeMillis() - created.toEpochMilli());
            if (hours > 0) return hours + "h";
            return "0m";
        } catch (Exception e) {
            return "n/a";
        }
    }
}
