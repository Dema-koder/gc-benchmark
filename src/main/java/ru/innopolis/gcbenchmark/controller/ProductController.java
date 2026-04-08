package ru.innopolis.gcbenchmark.controller;

import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import ru.innopolis.gcbenchmark.dto.ProductDto;
import ru.innopolis.gcbenchmark.service.ProductService;

import java.util.List;

@RestController
@RequestMapping("/api/products")
@RequiredArgsConstructor
public class ProductController {

    private final ProductService productService;

    // Лёгкий endpoint — cache hit, минимум объектов
    @GetMapping("/{id}")
    public ResponseEntity<ProductDto> getById(@PathVariable Long id) {
        return ResponseEntity.ok(productService.getById(id));
    }

    // Средний endpoint — список + маппинг в DTO
    @GetMapping
    public ResponseEntity<List<ProductDto>> getAllInStock() {
        return ResponseEntity.ok(productService.getAllInStock());
    }
}
