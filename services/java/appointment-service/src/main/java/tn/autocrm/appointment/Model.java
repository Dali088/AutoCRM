package tn.autocrm.appointment;

import jakarta.validation.constraints.NotNull;
import java.time.LocalDateTime;
import java.util.UUID;
import tn.autocrm.common.Showroom;

final class Model {

    enum Type { TEST_DRIVE, MAINTENANCE }

    enum Status { BOOKED, DONE, CANCELLED }

    /** Les modèles proposés à l'essai ou pris en charge à l'atelier. */
    enum Car {
        CITY("Atlas City"), CROSS("Atlas Cross"), EONE("Atlas E-One");

        final String label;

        Car(String label) {
            this.label = label;
        }
    }

    record Appointment(UUID id, UUID customerId, String customerName, String customerEmail, Type type,
                       String modelCode, String model, Showroom showroom, LocalDateTime startAt, Status status) {}

    record AppointmentInput(@NotNull UUID customerId, @NotNull Type type, @NotNull Car modelCode,
                            @NotNull Showroom showroom, @NotNull LocalDateTime startAt) {}

    record StatusInput(@NotNull Status status) {}

    private Model() {}
}
