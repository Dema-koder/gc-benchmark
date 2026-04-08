package ru.innopolis.gcbenchmark.service;

import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import ru.innopolis.gcbenchmark.dto.CreateOrderRequest;
import ru.innopolis.gcbenchmark.dto.OrderDto;
import ru.innopolis.gcbenchmark.entity.Order;
import ru.innopolis.gcbenchmark.entity.Product;
import ru.innopolis.gcbenchmark.entity.User;
import ru.innopolis.gcbenchmark.repository.OrderRepository;

import java.math.BigDecimal;
import java.util.List;

@Service
@RequiredArgsConstructor
public class OrderService {

    private final OrderRepository orderRepository;
    private final UserService userService;
    private final ProductService productService;

    // Write-heavy — создание заказа: транзакция, несколько JOIN, DTO маппинг
    @Transactional
    public OrderDto createOrder(CreateOrderRequest request) {
        User user = userService.getEntityById(request.userId());
        List<Product> products = productService.getEntitiesByIds(request.productIds());

        BigDecimal total = products.stream()
                .map(Product::getPrice)
                .reduce(BigDecimal.ZERO, BigDecimal::add);

        Order order = new Order();
        order.setUser(user);
        order.setProducts(products);
        order.setTotalAmount(total);
        order.setStatus("PENDING");

        return OrderDto.from(orderRepository.save(order));
    }

    // Read-heavy — загрузка заказов с JOIN FETCH
    @Transactional(readOnly = true)
    public List<OrderDto> getOrdersByUser(Long userId) {
        return orderRepository.findByUserIdWithProducts(userId).stream()
                .map(OrderDto::from)
                .toList();
    }

    @Transactional(readOnly = true)
    public List<OrderDto> getOrdersByStatus(String status) {
        return orderRepository.findByStatusWithDetails(status).stream()
                .map(OrderDto::from)
                .toList();
    }
}
