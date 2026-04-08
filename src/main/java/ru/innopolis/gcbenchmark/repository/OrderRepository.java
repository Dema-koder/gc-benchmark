package ru.innopolis.gcbenchmark.repository;

import ru.innopolis.gcbenchmark.entity.Order;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
public interface OrderRepository extends JpaRepository<Order, Long> {

    @Query("SELECT o FROM Order o JOIN FETCH o.products WHERE o.user.id = :userId")
    List<Order> findByUserIdWithProducts(Long userId);

    @Query("SELECT o FROM Order o JOIN FETCH o.user JOIN FETCH o.products WHERE o.status = :status")
    List<Order> findByStatusWithDetails(String status);
}
