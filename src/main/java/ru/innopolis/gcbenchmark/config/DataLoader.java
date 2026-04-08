package ru.innopolis.gcbenchmark.config;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
import ru.innopolis.gcbenchmark.entity.Order;
import ru.innopolis.gcbenchmark.entity.Product;
import ru.innopolis.gcbenchmark.entity.User;
import ru.innopolis.gcbenchmark.repository.OrderRepository;
import ru.innopolis.gcbenchmark.repository.ProductRepository;
import ru.innopolis.gcbenchmark.repository.UserRepository;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;

@Slf4j
@Component
@RequiredArgsConstructor
public class DataLoader implements CommandLineRunner {

    private final UserRepository userRepository;
    private final ProductRepository productRepository;
    private final OrderRepository orderRepository;

    private static final int USERS = 500;
    private static final int PRODUCTS = 200;
    private static final int ORDERS = 2000;

    @Override
    @Transactional
    public void run(String... args) {
        if (userRepository.count() > 0) {
            log.info("Data already loaded, skipping...");
            return;
        }

        log.info("Loading test data...");
        Random random = new Random(42);

        // Создаём пользователей
        List<User> users = new ArrayList<>();
        for (int i = 0; i < USERS; i++) {
            User user = new User();
            user.setEmail("user" + i + "@test.com");
            user.setName("User " + i);
            users.add(user);
        }
        users = userRepository.saveAll(users);
        log.info("Created {} users", users.size());

        // Создаём продукты
        List<Product> products = new ArrayList<>();
        String[] categories = {"Laptop", "Phone", "Tablet", "Monitor", "Keyboard"};
        for (int i = 0; i < PRODUCTS; i++) {
            Product product = new Product();
            product.setName(categories[i % categories.length] + " Model " + i);
            product.setPrice(BigDecimal.valueOf(100 + random.nextInt(2000)));
            product.setStock(random.nextInt(100) + 1);
            product.setDescription("Description for product " + i + " - high quality item");
            products.add(product);
        }
        products = productRepository.saveAll(products);
        log.info("Created {} products", products.size());

        // Создаём заказы — shuffle гарантирует уникальность продуктов в заказе
        List<Order> orders = new ArrayList<>();
        String[] statuses = {"PENDING", "CONFIRMED", "SHIPPED", "DELIVERED"};
        for (int i = 0; i < ORDERS; i++) {
            Order order = new Order();
            order.setUser(users.get(random.nextInt(users.size())));

            // Перемешиваем и берём первые N — без дубликатов
            List<Product> shuffled = new ArrayList<>(products);
            Collections.shuffle(shuffled, random);
            int productCount = random.nextInt(3) + 1;
            List<Product> orderProducts = shuffled.subList(0, productCount);

            order.setProducts(new ArrayList<>(orderProducts));

            BigDecimal total = orderProducts.stream()
                    .map(Product::getPrice)
                    .reduce(BigDecimal.ZERO, BigDecimal::add);
            order.setTotalAmount(total);
            order.setStatus(statuses[random.nextInt(statuses.length)]);
            orders.add(order);
        }
        orderRepository.saveAll(orders);
        log.info("Created {} orders", orders.size());
        log.info("Test data loaded successfully!");
    }
}
