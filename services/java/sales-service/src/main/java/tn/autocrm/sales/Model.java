package tn.autocrm.sales;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.PositiveOrZero;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;
import tn.autocrm.common.Showroom;

final class Model {

    record CarModel(String code, String name, BigDecimal price) {}

    enum Source { WEB, PHONE, SHOWROOM, TEST_DRIVE }

    record Lead(UUID id, UUID customerId, String customerName, String customerEmail, String modelCode, String model,
                BigDecimal modelPrice, Showroom showroom, Source source, BigDecimal budget, LeadStatus status,
                BigDecimal amount, Instant createdAt, Instant updatedAt) {}

    record LeadInput(@NotNull UUID customerId, @NotBlank String modelCode, @NotNull Showroom showroom,
                     @NotNull Source source, @Positive BigDecimal budget) {}

    record StatusInput(@NotNull LeadStatus status) {}

    record Quote(UUID id, BigDecimal price, BigDecimal discount, BigDecimal total, Instant createdAt) {}

    record QuoteInput(@NotNull @PositiveOrZero @DecimalMax("20") BigDecimal discount) {}

    private Model() {}
}
