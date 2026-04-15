package com.ehs.domain.model;

import java.util.Objects;

/**
 * 图谱 ID - 值对象
 */
public class GraphId {
    private final String value;

    public GraphId(String value) {
        if (value == null || value.isBlank()) {
            throw new IllegalArgumentException("GraphId cannot be null or blank");
        }
        this.value = value;
    }

    public String getValue() {
        return value;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (o == null || getClass() != o.getClass()) return false;
        GraphId graphId = (GraphId) o;
        return Objects.equals(value, graphId.value);
    }

    @Override
    public int hashCode() {
        return Objects.hash(value);
    }

    @Override
    public String toString() {
        return value;
    }
}
