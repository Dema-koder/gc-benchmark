package ru.innopolis.gcbenchmark.service;

import lombok.RequiredArgsConstructor;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import ru.innopolis.gcbenchmark.dto.ProductDto;
import ru.innopolis.gcbenchmark.entity.Product;
import ru.innopolis.gcbenchmark.repository.ProductRepository;

import java.util.List;

@Service
@RequiredArgsConstructor
public class ProductService {

    private final ProductRepository productRepository;

    // Кэшируем — read-heavy, долгоживущие объекты в кэше (интересно для GC)
    @Cacheable("products")
    @Transactional(readOnly = true)
    public ProductDto getById(Long id) {
        return productRepository.findById(id)
                .map(ProductDto::from)
                .orElseThrow(() -> new RuntimeException("Product not found: " + id));
    }

    @Cacheable("products-all")
    @Transactional(readOnly = true)
    public List<ProductDto> getAllInStock() {
        return productRepository.findAllInStock().stream()
                .map(ProductDto::from)
                .toList();
    }

    @Transactional(readOnly = true)
    public List<Product> getEntitiesByIds(List<Long> ids) {
        return productRepository.findAllByIds(ids);
    }
}
