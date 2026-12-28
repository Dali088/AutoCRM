package tn.autocrm.appointment;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;
import tn.autocrm.appointment.Model.Appointment;
import tn.autocrm.appointment.Model.Status;
import tn.autocrm.common.Showroom;

@Repository
class AppointmentRepository {

    private final JdbcClient jdbc;

    AppointmentRepository(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    List<Appointment> upcoming(LocalDateTime from, Showroom showroom, int limit) {
        return jdbc.sql("""
                SELECT * FROM appointment
                WHERE start_at >= :from AND (:showroom::text IS NULL OR showroom = :showroom)
                ORDER BY start_at, id LIMIT :limit""")
                .param("from", from).param("showroom", showroom == null ? null : showroom.name(), java.sql.Types.VARCHAR)
                .param("limit", limit).query(Appointment.class).list();
    }

    Optional<Appointment> find(UUID id) {
        return jdbc.sql("SELECT * FROM appointment WHERE id = ?").param(id).query(Appointment.class).optional();
    }

    /** Verrou sur le créneau jusqu'à la fin de la transaction : pas de surréservation, même entre pods. */
    int lockSlotAndCount(Showroom showroom, LocalDateTime start) {
        jdbc.sql("SELECT pg_advisory_xact_lock(hashtextextended(?, 0))").param(showroom + "@" + start)
                .query((rs, n) -> n).list();
        return jdbc.sql("SELECT count(*) FROM appointment WHERE showroom = ? AND start_at = ? AND status <> 'CANCELLED'")
                .params(showroom.name(), start).query(Integer.class).single();
    }

    void insert(Appointment a) {
        jdbc.sql("""
                INSERT INTO appointment (id, customer_id, customer_name, customer_email, type, model_code, model,
                                         showroom, start_at, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""")
                .params(a.id(), a.customerId(), a.customerName(), a.customerEmail(), a.type().name(), a.modelCode(),
                        a.model(), a.showroom().name(), a.startAt(), a.status().name()).update();
    }

    /** @return faux si le rendez-vous n'est plus au statut BOOKED. */
    boolean close(UUID id, Status status) {
        return jdbc.sql("UPDATE appointment SET status = ? WHERE id = ? AND status = 'BOOKED'")
                .params(status.name(), id).update() == 1;
    }

    /** SKIP LOCKED : chaque pod prend des rendez-vous différents, aucun rappel en double. */
    List<Appointment> takeToRemind(LocalDateTime from, LocalDateTime to) {
        return jdbc.sql("""
                UPDATE appointment SET reminded = true WHERE id IN (
                    SELECT id FROM appointment
                    WHERE status = 'BOOKED' AND NOT reminded AND start_at BETWEEN ? AND ?
                    ORDER BY start_at LIMIT 100 FOR UPDATE SKIP LOCKED)
                RETURNING *""").params(from, to).query(Appointment.class).list();
    }
}
