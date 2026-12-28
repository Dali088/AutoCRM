package tn.autocrm.appointment;

import io.micrometer.core.instrument.MeterRegistry;
import java.time.Clock;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import tn.autocrm.appointment.Model.Appointment;
import tn.autocrm.appointment.Model.AppointmentInput;
import tn.autocrm.appointment.Model.Status;
import tn.autocrm.appointment.Model.Type;
import tn.autocrm.common.CustomerClient.Customer;
import tn.autocrm.common.Outbox;
import tn.autocrm.common.Topics;

@Service
class AppointmentService {

    private static final DateTimeFormatter FORMAT = DateTimeFormatter.ofPattern("dd/MM/yyyy 'à' HH:mm");

    private final AppointmentRepository repo;
    private final Outbox outbox;
    private final Clock clock;
    private final MeterRegistry metrics;

    AppointmentService(AppointmentRepository repo, Outbox outbox, Clock clock, MeterRegistry metrics) {
        this.repo = repo;
        this.outbox = outbox;
        this.clock = clock;
        this.metrics = metrics;
    }

    /** À vérifier avant d'interroger customer-service : une demande invalide ne coûte aucun appel réseau. */
    void checkSlot(LocalDateTime start) {
        Slots.problem(start, LocalDateTime.now(clock)).ifPresent(reason -> {
            throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_CONTENT, reason);
        });
    }

    @Transactional
    public Appointment book(AppointmentInput in, Customer customer) {
        if (repo.lockSlotAndCount(in.showroom(), in.startAt()) >= Slots.CAPACITY) {
            metrics.counter("crm.appointments", "event", "refused").increment();
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Ce créneau est complet");
        }
        var appointment = new Appointment(UUID.randomUUID(), customer.id(), customer.fullName(), customer.email(),
                in.type(), in.modelCode().name(), in.modelCode().label, in.showroom(), in.startAt(), Status.BOOKED);
        repo.insert(appointment);
        publish("appointment.booked", appointment);
        send(appointment, "Rendez-vous confirmé", "est confirmé");
        return appointment;
    }

    @Transactional
    public Appointment close(UUID id, Status status) {
        if (status == Status.BOOKED) {
            throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_CONTENT, "Statut attendu : DONE ou CANCELLED");
        }
        if (repo.find(id).isEmpty()) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Rendez-vous introuvable");
        }
        if (!repo.close(id, status)) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Ce rendez-vous est déjà clos");
        }
        Appointment appointment = repo.find(id).orElseThrow();
        publish(status == Status.DONE ? "appointment.done" : "appointment.cancelled", appointment);
        if (status == Status.CANCELLED) {
            send(appointment, "Rendez-vous annulé", "est annulé");
        }
        return appointment;
    }

    /** Rappel envoyé une seule fois, dans les 24 heures qui précèdent le rendez-vous. */
    @Scheduled(fixedDelay = 60_000, initialDelay = 10_000)
    @Transactional
    public void remind() {
        LocalDateTime now = LocalDateTime.now(clock);
        repo.takeToRemind(now, now.plusDays(1)).forEach(a -> send(a, "Rappel de rendez-vous", "approche"));
    }

    private void publish(String event, Appointment appointment) {
        outbox.event(Topics.APPOINTMENTS, event, appointment.id(), appointment);
        metrics.counter("crm.appointments", "event", event.substring(event.indexOf('.') + 1)).increment();
    }

    private void send(Appointment a, String subject, String verb) {
        String what = a.type() == Type.TEST_DRIVE ? "essai" : "entretien";
        outbox.notifyCustomer(a.customerId(), a.customerEmail(), subject,
                "Bonjour %s, votre rendez-vous (%s %s, %s) du %s %s.".formatted(
                        a.customerName(), what, a.model(), a.showroom(), a.startAt().format(FORMAT), verb));
    }
}
