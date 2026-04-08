package ru.innopolis.gcbenchmark.dto;

import ru.innopolis.gcbenchmark.entity.Order;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;

public record OrderDto(Long id, Long userId, List<Long> productIds,
                       BigDecimal totalAmount, String status, LocalDateTime createdAt) {
    public static OrderDto from(Order o) {
        List<Long> productIds = o.getProducts().stream()
                .map(p -> p.getId()).toList();
        return new OrderDto(o.getId(), o.getUser().getId(),
                productIds, o.getTotalAmount(), o.getStatus(), o.getCreatedAt());
    }
}
