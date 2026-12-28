package tn.autocrm.customer;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

/** Objets échangés par l'API. */
final class Model {

    record Customer(UUID id, String firstName, String lastName, String email, String phone, String city,
                    Instant createdAt) {}

    record CustomerInput(@NotBlank @Size(max = 80) String firstName,
                         @NotBlank @Size(max = 80) String lastName,
                         @NotBlank @Email @Size(max = 200) String email,
                         @NotBlank @Pattern(regexp = "\\+?[0-9 ]{8,20}", message = "numéro invalide") String phone,
                         @NotBlank @Size(max = 80) String city) {}

    record Vehicle(UUID id, String model, String plate, LocalDate purchasedOn) {}

    enum InteractionType { CALL, EMAIL, VISIT, NOTE, LEAD, APPOINTMENT, PURCHASE }

    record Interaction(UUID id, InteractionType type, String summary, Instant occurredAt) {}

    record InteractionInput(@NotNull InteractionType type, @NotBlank @Size(max = 500) String summary) {}

    record Page<T>(List<T> items, long total) {}

    private Model() {}
}
