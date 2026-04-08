package ru.innopolis.gcbenchmark.dto;

import ru.innopolis.gcbenchmark.entity.Product;
import java.math.BigDecimal;

public record ProductDto(Long id, String name, BigDecimal price, Integer stock, String description) {
    public static ProductDto from(Product p) {
        return new ProductDto(p.getId(), p.getName(), p.getPrice(), p.getStock(), p.getDescription());
    }
}
