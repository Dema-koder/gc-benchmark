package ru.innopolis.gcbenchmark.dto;

import ru.innopolis.gcbenchmark.entity.User;
import java.time.LocalDateTime;

public record UserDto(Long id, String email, String name, LocalDateTime createdAt) {
    public static UserDto from(User u) {
        return new UserDto(u.getId(), u.getEmail(), u.getName(), u.getCreatedAt());
    }
}
