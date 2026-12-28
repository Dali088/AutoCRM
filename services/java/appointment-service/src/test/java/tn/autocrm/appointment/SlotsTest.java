package tn.autocrm.appointment;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.LocalDateTime;
import org.junit.jupiter.api.Test;

class SlotsTest {

    private static final LocalDateTime MONDAY_9H = LocalDateTime.of(2027, 1, 4, 9, 0);

    private static boolean valid(LocalDateTime start) {
        return Slots.problem(start, MONDAY_9H).isEmpty();
    }

    @Test
    void acceptsOpeningHours() {
        assertThat(valid(MONDAY_9H.withHour(10))).isTrue();
        assertThat(valid(MONDAY_9H.withHour(17))).isTrue();
        assertThat(valid(MONDAY_9H.plusDays(1).withHour(8))).isTrue();
    }

    @Test
    void refusesInvalidSlots() {
        assertThat(valid(MONDAY_9H)).as("maintenant").isFalse();
        assertThat(valid(MONDAY_9H.withHour(8))).as("passé").isFalse();
        assertThat(valid(MONDAY_9H.withHour(18))).as("fermé le soir").isFalse();
        assertThat(valid(MONDAY_9H.withHour(10).withMinute(30))).as("demi-heure").isFalse();
        assertThat(valid(MONDAY_9H.plusDays(6).withHour(10))).as("dimanche").isFalse();
    }
}
