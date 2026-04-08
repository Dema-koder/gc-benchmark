package ru.innopolis.gcbenchmark.dto;

import java.util.List;

public record CreateOrderRequest(Long userId, List<Long> productIds) {}
