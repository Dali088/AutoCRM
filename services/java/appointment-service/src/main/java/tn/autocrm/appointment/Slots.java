package tn.autocrm.appointment;

import java.time.DayOfWeek;
import java.time.LocalDateTime;
import java.time.temporal.ChronoUnit;
import java.util.Optional;

/** Règles des créneaux : une heure pleine, de 8 h à 18 h, sauf le dimanche. */
final class Slots {

    static final int CAPACITY = 3;
    private static final int OPENING = 8;
    private static final int LAST_START = 17;

    /** @return la raison du refus, ou vide si le créneau est valide. */
    static Optional<String> problem(LocalDateTime start, LocalDateTime now) {
        if (!start.isAfter(now)) {
            return Optional.of("Le créneau est déjà passé");
        }
        if (!start.equals(start.truncatedTo(ChronoUnit.HOURS))) {
            return Optional.of("Un créneau commence à l'heure pile");
        }
        if (start.getDayOfWeek() == DayOfWeek.SUNDAY) {
            return Optional.of("Les concessions sont fermées le dimanche");
        }
        if (start.getHour() < OPENING || start.getHour() > LAST_START) {
            return Optional.of("Les concessions sont ouvertes de 8 h à 18 h");
        }
        return Optional.empty();
    }

    private Slots() {}
}
