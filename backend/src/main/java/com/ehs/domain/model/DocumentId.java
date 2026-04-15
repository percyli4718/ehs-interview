package com.ehs.domain.model;

import java.util.Objects;

/**
 * 文档 ID - 值对象
 *
 * DDD Value Object: 无标识，通过属性值判断相等性
 */
public class DocumentId {
    private final String value;

    public DocumentId(String value) {
        if (value == null || value.isBlank()) {
            throw new IllegalArgumentException("DocumentId cannot be null or blank");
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
        DocumentId that = (DocumentId) o;
        return Objects.equals(value, that.value);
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
